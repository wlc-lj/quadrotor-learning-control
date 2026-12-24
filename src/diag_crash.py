# -*- coding: utf-8 -*-
"""诊断: 加载 vfy_circle 检查具体终止原因与前 30 步的姿态/动作演化"""
import numpy as np
import torch
from quadenv import QuadEnv
from ppo import PPOAgent

env = QuadEnv(task="circle", seed=0)
ag = PPOAgent(env.observation_space_shape if hasattr(env, "observation_space_shape") else 17, 4)
ag.load("D:/机器学习项目/drone_rl/results/checkpoints/vfy_circle.pt")

np.set_printoptions(precision=3, suppress=True)
for ep in range(3):
    o = env.reset()
    print(f"\n--- 回合 {ep} ---")
    for k in range(30):
        u = ag.act(o, deterministic=True)
        o2, r, done, info = env.step(u)
        rpy = env.s[6:9]; p = env.s[0:3]; v = env.s[3:6]
        if k < 12 or done:
            print(f"  t={env._t:5.2f} p={p} rpy={rpy} |v|={np.linalg.norm(v):.2f} "
                  f"u={u} r={r:.2f} done={done} term={info['terminated']}")
        o = o2
        if done:
            break
