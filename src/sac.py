# -*- coding: utf-8 -*-
"""
sac.py —— SAC(Soft Actor-Critic)从零实现

算法要点(对应 PPT 方法介绍页):
  1. 最大熵强化学习目标:  max E[Σ γ^t (r_t + α·H(π(·|s_t)))]
  2. 双 Q 网络取最小值(缓解 Q 过估计):  Q_target = r + γ(1-d)·(min Q' - α·logπ')
  3. 温度系数 α 自适应:  拉格朗日对偶优化, 目标熵取 -2
  4. 重参数化技巧:  z ~ N(μ,σ) 由网络直接生成, u = U0 + UA·tanh(z), U0=0.41(悬停油门)
     log π(u) = log N(z) - Σ log|du/dz|  (tanh 雅可比修正, 梯度可穿过采样)
  5. 软更新目标网络:  θ' ← τθ + (1-τ)θ', τ=0.005
超参数: lr=3e-4, batch=256, warmup=4000, replay 容量 30 万
"""
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from util import DEVICE, MET, build_mlp, log_row

# 动作压缩: u = U0 + UA·tanh(z)，语义同 ppo.py([推力指令, 角速率×3] ∈ [-1,1])
U0, UA = 0.0, 1.0


class SACAgent:
    def __init__(self, obs_dim, act_dim, hidden=64, lr=3e-4,
                 gamma=0.99, tau=0.005, batch=256, warmup=4000,
                 buffer_size=300_000, target_entropy=-2.0, alpha_lr=3e-4,
                 update_every=2):
        self.obs_dim, self.act_dim = obs_dim, act_dim
        self.gamma, self.tau, self.batch, self.warmup = gamma, tau, batch, warmup
        self.update_every = update_every   # UTD=0.5: 每2个环境步做1次梯度更新

        self.actor = build_mlp(obs_dim, act_dim, hidden, out="policy").to(DEVICE)
        self.q1 = build_mlp(obs_dim + act_dim, 1, hidden, out="value").to(DEVICE)
        self.q2 = build_mlp(obs_dim + act_dim, 1, hidden, out="value").to(DEVICE)
        self.q1_t = build_mlp(obs_dim + act_dim, 1, hidden, out="value").to(DEVICE)
        self.q2_t = build_mlp(obs_dim + act_dim, 1, hidden, out="value").to(DEVICE)
        self.q1_t.load_state_dict(self.q1.state_dict())
        self.q2_t.load_state_dict(self.q2.state_dict())
        for p in list(self.q1_t.parameters()) + list(self.q2_t.parameters()):
            p.requires_grad_(False)

        # 可学习高斯 std(状态无关, PPO 同款结构对照) 与 温度 α
        self.log_std = nn.Parameter(torch.full((act_dim,), -2.0, device=DEVICE))
        self.log_alpha = torch.zeros(1, requires_grad=True, device=DEVICE)
        self.target_entropy = target_entropy

        self.actor_opt = torch.optim.Adam(self.actor.parameters(), lr=lr)
        self.q_opt = torch.optim.Adam(list(self.q1.parameters())
                                     + list(self.q2.parameters()), lr=lr)
        self.alpha_opt = torch.optim.Adam([self.log_alpha], lr=alpha_lr)

        # 经验回放环形缓冲
        self.buf = dict(s=np.zeros((buffer_size, obs_dim), np.float32),
                        a=np.zeros((buffer_size, act_dim), np.float32),
                        r=np.zeros(buffer_size, np.float32),
                        s2=np.zeros((buffer_size, obs_dim), np.float32),
                        d=np.zeros(buffer_size, np.float32))
        self.ptr, self.n_stored = 0, 0

    # ---------------- 策略与对数概率 ----------------
    def _pi_params(self):
        return self.log_std.exp()

    def _sample_action(self, x):
        """重参数化采样: 返回 (u∈[0,1]^4, logπ(u), 梯度可传播)"""
        mu = self.actor(x)
        std = self._pi_params().expand_as(mu)
        z = mu + std * torch.randn_like(mu)
        a = torch.tanh(z)
        u = U0 + UA * a
        # log N(z; μ, σ)
        log_gauss = (-0.5 * ((z - mu) / std) ** 2 - torch.log(std)
                     - 0.5 * float(np.log(2 * np.pi))).sum(-1)
        # tanh 雅可比修正: du/dz = UA·(1 - a²)
        log_jac = (torch.log(1 - a ** 2 + 1e-6) + torch.log(
            torch.as_tensor(UA, device=DEVICE))).sum(-1)
        return u, log_gauss - log_jac

    def act(self, obs, deterministic=False):
        with torch.no_grad():
            x = torch.as_tensor(np.asarray(obs, np.float32),
                                device=DEVICE).unsqueeze(0)
            mu = self.actor(x)
            if deterministic:
                u = U0 + UA * torch.tanh(mu)
            else:
                std = self._pi_params().expand_as(mu)
                z = mu + std * torch.randn_like(mu)
                u = U0 + UA * torch.tanh(z)
            return u.squeeze(0).cpu().numpy()

    # ---------------- 训练 ----------------
    def train(self, env, total_steps, tag, log_every=2000):
        o = env.reset()
        ep_ret, ep_len, ep_err = 0.0, 0, 0.0
        rows, t0 = [], time.time()
        for step in range(1, total_steps + 1):
            if step <= self.warmup:
                u = np.random.uniform(-0.3, 0.3, self.act_dim)   # 温和探索(杆量语义)
            else:
                u = self.act(o)
            o2, r, done, info = env.step(u)
            self._store(o, u, r, o2, float(info["terminated"]))   # 仅坠机视为终止
            ep_ret += r
            ep_len += 1
            ep_err += np.linalg.norm(info["pos"] - env.p_ref(env._t))
            o = o2
            if done:
                rows.append((ep_ret, ep_len, ep_err / max(ep_len, 1)))
                o = env.reset()
                ep_ret, ep_len, ep_err = 0.0, 0, 0.0
            if step > self.warmup and step % self.update_every == 0:
                self._update()
            if step % log_every == 0:
                recent = rows[-min(len(rows), 20):]
                if recent:
                    mean_ret = float(np.mean([x[0] for x in recent]))
                    mean_len = float(np.mean([x[1] for x in recent]))
                    mean_err = float(np.mean([x[2] for x in recent]))
                    log_row(MET / f"train_{tag}.csv",
                            dict(steps=step, wall_s=round(time.time() - t0, 1),
                                 ep_ret=round(mean_ret, 2),
                                 ep_len=round(mean_len, 1),
                                 pos_err=round(mean_err, 4)))
                    print(f"  [{tag}] step{step:8d} ret={mean_ret:8.2f} "
                          f"len={mean_len:5.1f} err={mean_err:.3f}m "
                          f"({time.time() - t0:.0f}s)", flush=True)
                    rows.clear()
        return self

    def _store(self, s, a, r, s2, d):
        i = self.ptr
        self.buf["s"][i], self.buf["a"][i], self.buf["r"][i] = s, a, r
        self.buf["s2"][i], self.buf["d"][i] = s2, d
        self.ptr = (self.ptr + 1) % len(self.buf["r"])
        self.n_stored = min(self.n_stored + 1, len(self.buf["r"]))

    def _update(self):
        n = self.n_stored
        j = np.random.randint(0, n, size=self.batch)
        s = torch.as_tensor(self.buf["s"][j], device=DEVICE)
        a = torch.as_tensor(self.buf["a"][j], device=DEVICE)
        r = torch.as_tensor(self.buf["r"][j], device=DEVICE)
        s2 = torch.as_tensor(self.buf["s2"][j], device=DEVICE)
        d = torch.as_tensor(self.buf["d"][j], device=DEVICE)

        # 1. 双 Q 网络(熵正则贝尔曼目标)
        with torch.no_grad():
            u2, logp2 = self._sample_action(s2)
            q_in = torch.cat([s2, u2], dim=-1)
            q_t = torch.min(self.q1_t(q_in).squeeze(-1),
                            self.q2_t(q_in).squeeze(-1))
            target = r + self.gamma * (1 - d) * (q_t - self.log_alpha.exp() * logp2)
        q1v = self.q1(torch.cat([s, a], -1)).squeeze(-1)
        q2v = self.q2(torch.cat([s, a], -1)).squeeze(-1)
        q_loss = F.mse_loss(q1v, target) + F.mse_loss(q2v, target)
        self.q_opt.zero_grad()
        q_loss.backward()
        self.q_opt.step()

        # 2. 策略损失: α·logπ - min Q (重参数化保持梯度)
        u_new, logp = self._sample_action(s)
        q_pi = torch.min(self.q1(torch.cat([s, u_new], -1)).squeeze(-1),
                         self.q2(torch.cat([s, u_new], -1)).squeeze(-1))
        pi_loss = (self.log_alpha.exp().detach() * logp - q_pi).mean()
        self.actor_opt.zero_grad()
        pi_loss.backward()
        self.actor_opt.step()

        # 3. 温度自适应(目标熵)
        alpha_loss = -(self.log_alpha.exp() *
                      (logp.detach() + self.target_entropy)).mean()
        self.alpha_opt.zero_grad()
        alpha_loss.backward()
        self.alpha_opt.step()

        # 4. 目标网络软更新
        with torch.no_grad():
            for p, pt in zip(self.q1.parameters(), self.q1_t.parameters()):
                pt.mul_(1 - self.tau).add_(self.tau * p)
            for p, pt in zip(self.q2.parameters(), self.q2_t.parameters()):
                pt.mul_(1 - self.tau).add_(self.tau * p)

    # ---------------- 存取 ----------------
    def save(self, path):
        torch.save(dict(actor=self.actor.state_dict(),
                        q1=self.q1.state_dict(), q2=self.q2.state_dict(),
                        log_std=self.log_std.detach().cpu().numpy(),
                        log_alpha=self.log_alpha.detach().cpu().numpy()), str(path))

    def load(self, path):
        ck = torch.load(str(path), map_location=DEVICE)
        self.actor.load_state_dict(ck["actor"])
        self.q1.load_state_dict(ck["q1"])
        self.q2.load_state_dict(ck["q2"])
        self.log_std.data = torch.as_tensor(ck["log_std"], device=DEVICE)
        self.log_alpha.data = torch.as_tensor(ck["log_alpha"], device=DEVICE)
        return self
