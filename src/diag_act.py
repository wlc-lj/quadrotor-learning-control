# -*- coding: utf-8 -*-
"""诊断4: 打印策略原始均值动作, 判断是否饱和"""
import sys
import numpy as np
import torch
from quadenv import QuadEnv
from ppo import PPOAgent, CPU

ck = sys.argv[1] if len(sys.argv) > 1 else "vfy_circle2"
task = sys.argv[2] if len(sys.argv) > 2 else "circle"
env = QuadEnv(task=task, seed=0)
ag = PPOAgent(17, 4).load(f"D:/机器学习项目/drone_rl/results/checkpoints/{ck}.pt")
np.set_printoptions(precision=3, suppress=True)

o = env.reset()
print("初始 obs:", o)
for k in range(10):
    x = torch.as_tensor(ag.norm.normalize(o), dtype=torch.float32).unsqueeze(0)
    with torch.no_grad():
        mu = ag.actor(x).squeeze(0).numpy()
        u = ag.act(o, deterministic=True)
    o2, r, done, info = env.step(u)
    print(f" k={k} mu={mu} u={u} roll={env.s[6]:.3f} pitch={env.s[7]:.3f} "
          f"om={env.s[9:12]} err={np.linalg.norm(env.s[0:3]-env.p_ref(env._t)):.3f}")
    o = o2
    if done:
        print("  终止"); break
