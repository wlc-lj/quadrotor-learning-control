# -*- coding: utf-8 -*-
"""诊断7: 最基本的功能验证 —— 零动作是否完美悬停? 各通道响应符号是否正确?"""
import numpy as np
from quadenv import QuadEnv

np.set_printoptions(precision=3, suppress=True)

print("=== 测试1: 零动作 (=杆量回中) 应完美悬停 ===")
env = QuadEnv(task="hover", seed=0)
o = env.reset()
errs = []
for k in range(500):
    o, r, done, info = env.step(np.zeros(4))
    errs.append(np.linalg.norm(env.s[0:3] - np.array([0, 0, 1.0])))
    if done:
        print(f"  提前终止 k={k}, p={env.s[0:3]}")
        break
print(f"  500 步后: p={env.s[0:3]} 平均误差={np.mean(errs):.4f}m "
      f"最大误差={np.max(errs):.4f}m 累计奖励={sum(errs) and ''}")

print("\n=== 测试2: 推力通道阶跃 +0.2 (应上升) ===")
env.reset()
for k in range(25):
    env.step(np.array([0.2, 0, 0, 0]))
print(f"  0.5s 后 z={env.s[2]:.3f} (初值≈1.0, 应 >1)  vz={env.s[5]:.3f}")

print("\n=== 测试3: 滚转通道阶跃 +0.4 (期望 roll=0.2rad, 应向右移动) ===")
env.reset()
for k in range(50):
    env.step(np.array([0.0, 0.4, 0, 0]))
print(f"  1s 后 roll={env.s[6]:.3f} (应≈0.2)  y={env.s[1]:.3f}  z={env.s[2]:.3f}")

print("\n=== 测试4: 偏航角速率通道 +0.5 (应偏航约 1.5*0.5*1s=0.75rad) ===")
env.reset()
for k in range(50):
    env.step(np.array([0.0, 0, 0, 0.5]))
print(f"  1s 后 psi={env.s[8]:.3f} (应≈0.75)  yaw速率={env.s[11]:.3f}")
