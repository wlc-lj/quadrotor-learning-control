# -*- coding: utf-8 -*-
"""诊断9: 验证 PPO 单步更新的方向是否正确

正确行为: 更新后, 正优势样本的动作对数概率应上升, 负优势样本应下降。
"""
import numpy as np
import torch

from ppo import PPOAgent, U0, UA, CPU
from quadenv import QuadEnv
from util import CKPT

env = QuadEnv(task="circle", seed=107)
ag = PPOAgent(env._obs().shape[0], 4, hidden=128).load(CKPT / "bc_circle.pt")

# 先看初始确定性表现
ag.log_std.data.fill_(-10.0)          # 临时关掉噪声以便采集"好"数据
res0 = env.evaluate(lambda o: ag.act(o, deterministic=True), episodes=3)
print(f"更新前 pos RMSE = {res0['pos_rmse']:.4f} m")
ag.log_std.data.fill_(-1.8)

# 采集一个 rollout
N = ag.rollout
obs = np.zeros((N, ag.obs_dim), np.float32)
raw = np.zeros((N, ag.obs_dim), np.float32)
act = np.zeros((N, 4), np.float32)
rew = np.zeros(N, np.float32)
term = np.zeros(N, np.float32)
o = env.reset(); last_o2, last_term = o, False
for i in range(N):
    obs[i] = ag.norm.normalize(o); raw[i] = o
    a = ag.act(o)
    o2, r, done, info = env.step(a)
    act[i], rew[i], term[i] = a, r, float(info["terminated"])
    last_o2, last_term = o2, info["terminated"]
    o = env.reset() if done else o2
ag.norm.update(raw)
print(f"rollout 平均奖励 = {rew.mean():.3f}/步, 总回报 = {rew.sum():.1f}")

# 计算优势(与 _update 内部一致)
val = ag._value_batch(obs)
bootstrap = 0.0 if last_term else float(ag._value_batch(ag.norm.normalize(last_o2)[None])[0])
adv = np.zeros_like(rew); last = 0.0
for t in reversed(range(N)):
    nv = val[t + 1] if t < N - 1 else bootstrap
    nt = 1.0 - term[t]
    d = rew[t] + ag.gamma * nv * nt - val[t]
    last = d + ag.gamma * ag.lam * nt * last
    adv[t] = last
print(f"优势: mean={adv.mean():.3f} std={adv.std():.3f} "
      f"正样本占比={(adv > 0).mean():.1%}")

# 更新前后的对数概率
def logp_of(agent, o, a):
    X = torch.as_tensor(o, device=CPU)
    A = torch.as_tensor(a, device=CPU)
    z = torch.atanh(torch.clamp((A - U0) / UA, -0.999, 0.999))
    with torch.no_grad():
        _, lp = agent._logp_and_u(X, z=z)
    return lp.numpy()

lp_before = logp_of(ag, obs, act)
adv_n = (adv - adv.mean()) / (adv.std() + 1e-8)

# 只做 1 个 minibatch 的更新(隔离变量)
X = torch.as_tensor(obs, device=CPU)
A = torch.as_tensor(act, device=CPU)
j = torch.randperm(N)[:ag.mb_size]
_, logp = ag._logp_and_u(X[j], z=torch.atanh(
    torch.clamp((A[j] - U0) / UA, -0.999, 0.999)))
ratio = torch.exp(logp - torch.as_tensor(lp_before[j]))
print(f"更新前 ratio: mean={ratio.mean():.4f} (应≈1.0)")

ADV = torch.as_tensor(adv_n, dtype=torch.float32)
surr = torch.min(ratio * ADV[j], torch.clamp(ratio, 1 - ag.clip, 1 + ag.clip) * ADV[j])
pi_loss = -surr.mean()
v_loss = ((ag.critic(X[j]).squeeze(-1) - torch.as_tensor(adv[j] + val[j])) ** 2).mean()
loss = pi_loss + ag.vf_coef * v_loss
ag.opt.zero_grad(); loss.backward()
g_actor = sum(float(p.grad.abs().sum()) for p in ag.actor.parameters())
g_critic = sum(float(p.grad.abs().sum()) for p in ag.critic.parameters())
g_std = float(ag.log_std.grad.abs().sum())
print(f"梯度绝对值之和: actor={g_actor:.3e} critic={g_critic:.3e} log_std={g_std:.3e}")
ag.opt.step()

lp_after = logp_of(ag, obs, act)
d_lp = lp_after - lp_before
pos, neg = adv_n > 0, adv_n <= 0
print(f"\n更新后 Δlogπ:")
print(f"  正优势样本: {d_lp[pos].mean():+.5f}  (正确方向应为 正)")
print(f"  负优势样本: {d_lp[neg].mean():+.5f}  (正确方向应为 负)")
ok = d_lp[pos].mean() > 0 and d_lp[neg].mean() < 0
print(f"  → 更新方向{'正确' if ok else '错误!!'}")
