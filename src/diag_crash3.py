# -*- coding: utf-8 -*-
"""诊断3: 可指定 checkpoint, 打印崩溃瞬间的完整状态"""
import sys
import numpy as np
from quadenv import QuadEnv
from ppo import PPOAgent

task = sys.argv[1] if len(sys.argv) > 1 else "circle"
ck = sys.argv[2] if len(sys.argv) > 2 else "vfy_circle2"
env = QuadEnv(task=task, seed=0)
ag = PPOAgent(17, 4).load(f"D:/机器学习项目/drone_rl/results/checkpoints/{ck}.pt")
np.set_printoptions(precision=3, suppress=True)

lens = []
for ep in range(5):
    o = env.reset()
    for k in range(env.EP_LEN):
        u = ag.act(o, deterministic=True)
        o2, r, done, info = env.step(u)
        if done:
            p, rpy = env.s[0:3], env.s[6:9]
            why = []
            if p[2] < 0.05: why.append("z<0.05 坠落")
            if np.linalg.norm(p) > 3.5: why.append("越界")
            if abs(rpy[0]) > 1.0: why.append(f"|roll|={abs(rpy[0]):.2f}")
            if abs(rpy[1]) > 1.0: why.append(f"|pitch|={abs(rpy[1]):.2f}")
            print(f"  ep{ep}: 存活 {k:3d} 步 ({k*0.02:.2f}s) "
                  f"p={p} rpy={rpy} 终止原因={why or ['超时']} "
                  f"err={np.linalg.norm(p-env.p_ref(env._t)):.3f}")
            lens.append(k)
            break
    else:
        print(f"  ep{ep}: 满回合 500 步 (10s) 完成!")
        lens.append(500)
print(f"平均存活 {np.mean(lens):.0f} 步")
