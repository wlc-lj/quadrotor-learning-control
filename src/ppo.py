# -*- coding: utf-8 -*-
"""
ppo.py —— PPO(Proximal Policy Optimization)从零实现(CPU 推理优化版)

算法要点(对应 PPT 方法介绍页):
  1. 裁剪替代目标(信任域近似):
     L^CLIP(θ) = E[ min(r_t·Â_t, clip(r_t, 1-ε, 1+ε)·Â_t) ],  r_t = π_θ/π_θold
  2. GAE(λ) 优势估计: Â_t = Σ (γλ)^l δ_{t+l}, δ_t = r_t + γV(s') - V(s)
     —— 区分 terminated(坠机, 引导值置0) 与 truncated(超时, 保留引导值)
  3. Actor-Critic 联合损失: L = -L^CLIP + c_v·MSE(V, R̂) - c_e·H(π)
  4. 动作参数化: tanh 压缩高斯  u = U0 + UA·tanh(z), z~N(μ_θ, σ_θ)
     —— U0 取标称悬停油门(0.41), 故初始策略均值恰为悬停; log π(u) 含 tanh 雅可比修正
  5. 工程细节: minibatch 多轮更新 + 梯度裁剪 + 观测在线标准化
     logp/价值整批离线计算(而非逐步), 小网络用 CPU 免 GPU 往返开销

超参数: γ=0.99, λ=0.95, clip=0.2, rollout=2048, epochs=10, minibatch=256
"""
import time

import numpy as np
import torch
import torch.nn as nn

from util import MET, RunningNorm, build_mlp, log_row

CPU = torch.device("cpu")

# 动作压缩: u = U0 + UA·tanh(z)。动作语义为 [推力指令, 角速率指令]×3 ∈ [-1,1]，
# 故取 U0=0, UA=1 → 初始策略均值 μ=0 恰为"悬停推力 + 零角速率"，是理想的起点
U0, UA = 0.0, 1.0


class PPOAgent:
    def __init__(self, obs_dim: int, act_dim: int,
                 hidden=64, lr=3e-4, gamma=0.99, lam=0.95, clip=0.2,
                 epochs=10, mb_size=256, rollout=2048,
                 ent_coef=1e-3, vf_coef=0.5, max_grad=0.5):
        self.obs_dim, self.act_dim = obs_dim, act_dim
        self.gamma, self.lam, self.clip = gamma, lam, clip
        self.epochs, self.mb_size, self.rollout = epochs, mb_size, rollout
        self.ent_coef, self.vf_coef, self.max_grad = ent_coef, vf_coef, max_grad

        self.norm = RunningNorm(obs_dim)
        self.actor = build_mlp(obs_dim, act_dim, hidden, out="policy").to(CPU)
        self.critic = build_mlp(obs_dim, 1, hidden, out="value").to(CPU)
        self.log_std = nn.Parameter(torch.full((act_dim,), -2.0))
        self.opt = torch.optim.Adam(
            list(self.actor.parameters()) + list(self.critic.parameters())
            + [self.log_std], lr=lr)

        self._std_lo, self._std_hi = -4.0, 0.5   # log σ 裁剪范围(下限放松: 本任务探索噪声须极小)

    # ---------------- 动作分布 ----------------
    def _mu_std(self, x):
        mu = self.actor(x)
        log_std = torch.clamp(self.log_std, self._std_lo, self._std_hi)
        return mu, log_std.expand_as(mu)

    def _logp_and_u(self, x, z=None):
        """重参数化: 返回 (u, log π(u)); z 提供时按 z 计算(用于复现采样)"""
        mu, log_std = self._mu_std(x)
        std = log_std.exp()
        z = mu + std * torch.randn_like(mu) if z is None else z
        th = torch.tanh(z)
        u = U0 + UA * th
        log_n = (-0.5 * ((z - mu) / std) ** 2 - log_std
                 - 0.5 * float(np.log(2 * np.pi))).sum(-1)
        # 雅可比修正: log|du/dz| = log(UA) + log(1 - tanh²)
        log_jac = (torch.log(torch.as_tensor(UA)) +
                   torch.log(1 - th ** 2 + 1e-6)).sum(-1)
        return u, log_n - log_jac

    def act(self, obs, deterministic=False):
        with torch.no_grad():
            x = torch.as_tensor(self.norm.normalize(obs), device=CPU).unsqueeze(0)
            mu = self.actor(x)
            if deterministic:
                u = U0 + UA * torch.tanh(mu)
            else:
                mu, log_std = self._mu_std(x)
                z = mu + log_std.exp() * torch.randn_like(mu)
                u = U0 + UA * torch.tanh(z)
            return u.squeeze(0).numpy()

    # ---------------- 训练循环 ----------------
    def train(self, env, total_steps: int, tag: str, log_every: int = 10):
        obs_buf = np.zeros((self.rollout, self.obs_dim), dtype=np.float32)  # 已归一化
        raw_buf = np.zeros((self.rollout, self.obs_dim), dtype=np.float32)  # 原始(更新统计量用)
        act_buf = np.zeros((self.rollout, self.act_dim), dtype=np.float32)
        rew_buf = np.zeros(self.rollout, dtype=np.float32)
        term_buf = np.zeros(self.rollout, dtype=np.float32)   # 仅坠机=1
        val_buf = np.zeros(self.rollout, dtype=np.float32)

        o = env.reset()
        ep_ret, ep_len, ep_err = 0.0, 0, 0.0
        rows = []
        it, step, t0 = 0, 0, time.time()
        while step < total_steps:
            last_o2, last_term = o, False
            for i in range(self.rollout):
                # 关键: 采样时即归一化并缓存。若在 _update 里用"更新后的统计量"重算 log π_old,
                # 与生成动作的分布不一致, ratio 从第一步起就不为 1, 裁剪目标失效(实测会毁掉策略)
                obs_buf[i] = self.norm.normalize(o)
                raw_buf[i] = o
                a = self.act(o)
                o2, r, done, info = env.step(a)
                act_buf[i], rew_buf[i] = a, r
                term_buf[i] = float(info["terminated"])
                ep_ret += r
                ep_len += 1
                ep_err += np.linalg.norm(info["pos"] - env.p_ref(env._t))
                last_o2, last_term = o2, info["terminated"]
                step += 1
                if done:
                    rows.append((ep_ret, ep_len, ep_err / max(ep_len, 1)))
                    o = env.reset()
                    ep_ret, ep_len, ep_err = 0.0, 0, 0.0
                else:
                    o = o2
            # 观测统计批量更新(用原始观测)
            self.norm.update(raw_buf)
            self._update(obs_buf, act_buf, rew_buf, term_buf,
                         self.norm.normalize(last_o2), last_term)
            it += 1
            if it % log_every == 0:
                recent = rows[-min(len(rows), 30):]
                if recent:
                    mean_ret = float(np.mean([x[0] for x in recent]))
                    mean_len = float(np.mean([x[1] for x in recent]))
                    mean_err = float(np.mean([x[2] for x in recent]))
                    log_row(MET / f"train_{tag}.csv",
                            dict(iteration=it, steps=step,
                                 wall_s=round(time.time() - t0, 1),
                                 ep_ret=round(mean_ret, 2),
                                 ep_len=round(mean_len, 1),
                                 pos_err=round(mean_err, 4)))
                    print(f"  [{tag}] it{it:4d} step{step:8d} "
                          f"ret={mean_ret:8.2f} len={mean_len:5.1f} "
                          f"err={mean_err:.3f}m  ({time.time() - t0:.0f}s)",
                          flush=True)
                    rows.clear()
        return self

    # ---------------- GAE + 更新 ----------------
    def _value_batch(self, obs_n):
        """obs_n 为已归一化观测"""
        with torch.no_grad():
            X = torch.as_tensor(np.asarray(obs_n, dtype=np.float32), device=CPU)
            return self.critic(X).squeeze(-1).numpy()

    def _update(self, obs, act, rew, term, last_o2, last_term):
        val = self._value_batch(obs)
        bootstrap = 0.0 if last_term else float(self._value_batch(last_o2[None])[0])
        adv = np.zeros_like(rew)
        last_gae = 0.0
        for t in reversed(range(len(rew))):
            next_v = val[t + 1] if t < len(rew) - 1 else bootstrap
            nonterm = 1.0 - term[t]
            delta = rew[t] + self.gamma * next_v * nonterm - val[t]
            last_gae = delta + self.gamma * self.lam * nonterm * last_gae
            adv[t] = last_gae
        ret = adv + val

        # 旧策略 log π_old: 复用采样时的归一化观测, z = atanh((a-U0)/UA)
        X = torch.as_tensor(obs, device=CPU)
        A = torch.as_tensor(act, device=CPU)
        z_old = torch.atanh(torch.clamp((A - U0) / UA, -0.999, 0.999))
        with torch.no_grad():
            _, logp_old = self._logp_and_u(X, z=z_old)
            logp_old = logp_old.numpy()

        RT = torch.as_tensor(ret, dtype=torch.float32)
        ADV = torch.as_tensor(adv, dtype=torch.float32)
        ADV = (ADV - ADV.mean()) / (ADV.std() + 1e-8)
        n = len(rew)
        for _ in range(self.epochs):
            idx = torch.randperm(n)
            for s in range(0, n, self.mb_size):
                j = idx[s:s + self.mb_size]
                _, logp = self._logp_and_u(X[j], z=torch.atanh(
                    torch.clamp((A[j] - U0) / UA, -0.999, 0.999)))
                ratio = torch.exp(logp - torch.as_tensor(logp_old[j]))
                surr = torch.min(ratio * ADV[j],
                                 torch.clamp(ratio, 1 - self.clip,
                                             1 + self.clip) * ADV[j])
                pi_loss = -surr.mean()
                v_loss = ((self.critic(X[j]).squeeze(-1) - RT[j]) ** 2).mean()
                # 策略熵: 解析高斯熵(近似, tanh 修正忽略常数)
                mu, log_std = self._mu_std(X[j])
                ent = (log_std + 0.5 * float(np.log(2 * np.pi * np.e))).sum(-1).mean()
                loss = pi_loss + self.vf_coef * v_loss - self.ent_coef * ent
                self.opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(
                    list(self.actor.parameters()) + list(self.critic.parameters())
                    + [self.log_std], self.max_grad)
                self.opt.step()

    # ---------------- 存取 ----------------
    def save(self, path):
        torch.save(dict(actor=self.actor.state_dict(),
                        critic=self.critic.state_dict(),
                        log_std=self.log_std.detach().numpy(),
                        norm=self.norm.state_dict()), str(path))

    def load(self, path):
        ck = torch.load(str(path), map_location=CPU)
        self.actor.load_state_dict(ck["actor"])
        self.critic.load_state_dict(ck["critic"])
        self.log_std.data = torch.as_tensor(ck["log_std"])
        self.norm.load_state_dict(ck["norm"])
        return self
