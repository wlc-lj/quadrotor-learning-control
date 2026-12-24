# -*- coding: utf-8 -*-
"""诊断6: 探测策略对"高度误差"和"高度速度误差"的推力响应符号"""
import numpy as np
from ppo import PPOAgent

ag = PPOAgent(17, 4).load("D:/机器学习项目/drone_rl/results/checkpoints/vfy_c8.pt")

base = np.zeros(17, dtype=np.float32)
base[13:17] = 0.0            # prev_u

print("观测分量索引: 0-2 位置误差(x,y,z) | 3-5 速度误差 | 6-8 欧拉角 | 9-11 角速度/5 | 12 偏航误差")
print("\n--- 单独改变 z 向位置误差 (正=无人机偏低, 应加大推力) ---")
for z in [-0.3, -0.15, 0.0, 0.15, 0.3]:
    o = base.copy(); o[2] = z
    u = ag.act(o, deterministic=True)
    print(f"  e_pz={z:+.2f} → 推力指令 u0={u[0]:+.3f}  (T={9.81*(1+0.8*u[0]):5.2f} N)")

print("\n--- 单独改变 z 向速度误差 (正=无人机在下沉, 应加大推力) ---")
for z in [-1.0, -0.5, 0.0, 0.5, 1.0]:
    o = base.copy(); o[5] = z
    u = ag.act(o, deterministic=True)
    print(f"  e_vz={z:+.2f} → 推力指令 u0={u[0]:+.3f}  (T={9.81*(1+0.8*u[0]):5.2f} N)")

print("\n--- 单独改变 x 向位置误差 (正=无人机偏后, 应前倾) ---")
for x in [-0.3, 0.0, 0.3]:
    o = base.copy(); o[0] = x
    u = ag.act(o, deterministic=True)
    print(f"  e_px={x:+.2f} → u={np.round(u,3)}  (姿态指令 roll={u[1]*0.5:+.3f} pitch={u[2]*0.5:+.3f} rad)")
