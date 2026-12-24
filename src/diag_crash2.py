# -*- coding: utf-8 -*-
"""诊断2: 完整回合, 找崩溃时刻"""
import numpy as np
from quadenv import QuadEnv
from ppo import PPOAgent

env = QuadEnv(task="circle", seed=0)
ag = PPOAgent(17, 4).load("D:/机器学习项目/drone_rl/results/checkpoints/vfy_circle.pt")
np.set_printoptions(precision=3, suppress=True)

for ep in range(2):
    o = env.reset()
    print(f"\n--- 回合 {ep} ---")
    for k in range(env.EP_LEN):
        u = ag.act(o, deterministic=True)
        o2, r, done, info = env.step(u)
        if k % 25 == 0 or done:
            pr = env.p_ref(env._t)
            print(f"  k={k:3d} t={env._t:5.2f} p={env.s[0:3]} ref={pr} "
                  f"err={np.linalg.norm(env.s[0:3]-pr):.3f} rpy={env.s[6:9]} "
                  f"r={r:.2f} term={info['terminated']}")
        o = o2
        if done:
            break
