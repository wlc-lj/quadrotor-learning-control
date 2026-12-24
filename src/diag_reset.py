# -*- coding: utf-8 -*-
"""诊断: 检查各任务的初始观测误差 + 零动作(0.5)下的存活情况"""
import numpy as np
from quadenv import QuadEnv

for task in ["hover", "circle", "eight"]:
    env = QuadEnv(task=task, seed=0)
    o = env.reset()
    e_pos = o[0:3]
    e_vel = o[3:6]
    yaw_err = o[15]
    print(f"\n[{task}] 初始位置误差 = {np.round(e_pos,3)}  |e|={np.linalg.norm(e_pos):.3f} m")
    print(f"        初始速度误差 = {np.round(e_vel,3)}  |e|={np.linalg.norm(e_vel):.3f} m/s")
    print(f"        初始偏航误差 = {yaw_err:.3f} rad")
    # 恒定 0.5 油门(悬停油门) 能存活多久?
    o = env.reset(); steps = 0
    for _ in range(env.EP_LEN):
        o, r, done, info = env.step(np.full(4, 0.5))
        steps += 1
        if done:
            print(f"        恒定0.5油门存活 {steps} 步 -> 终止原因 pos={np.round(info['pos'],2)}")
            break
    else:
        print(f"        恒定0.5油门存活满 {steps} 步")
