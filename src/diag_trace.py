# -*- coding: utf-8 -*-
"""诊断5: 逐 10 步打印参考/实际/姿态/动作, 观察控制行为是否合理"""
import sys
import numpy as np
from quadenv import QuadEnv
from ppo import PPOAgent

task = sys.argv[1] if len(sys.argv) > 1 else "circle"
ck = sys.argv[2] if len(sys.argv) > 2 else "vfy_c8"
env = QuadEnv(task=task, seed=0)
ag = PPOAgent(17, 4).load(f"D:/机器学习项目/drone_rl/results/checkpoints/{ck}.pt")
np.set_printoptions(precision=2, suppress=True)

o = env.reset()
for k in range(80):
    u = ag.act(o, deterministic=True)
    o2, r, done, info = env.step(u)
    if k % 8 == 0:
        pr = env.p_ref(env._t)
        p, rpy = env.s[0:3], env.s[6:9]
        print(f"k={k:2d} err={np.linalg.norm(p-pr):.3f} "
              f"e_p={np.round(pr-p,2)} rpy={np.round(rpy,2)} "
              f"psiref={env.psi_ref(env._t):.2f} u={np.round(u,2)}")
    o = o2
    if done:
        print(f"终止于 k={k}, term={info['terminated']}, p={np.round(env.s[0:3],2)}, "
              f"rpy={np.round(env.s[6:9],2)}")
        break
