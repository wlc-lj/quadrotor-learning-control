# -*- coding: utf-8 -*-
"""诊断8: 闭环对比 BC 策略与教师 PID 的动作, 找出偏离起点"""
import numpy as np
from quadenv import QuadEnv
from pid import make_pid_policy
from ppo import PPOAgent

np.set_printoptions(precision=3, suppress=True)
task = "circle"
env = QuadEnv(task=task, seed=7)
ag = PPOAgent(20, 4).load("D:/机器学习项目/drone_rl/results/checkpoints/bc_circle.pt")
teacher = make_pid_policy(env)

o = env.reset()
print("初始 obs:", o)
for k in range(40):
    a_bc = ag.act(o, deterministic=True)
    a_t = teacher(o)
    if k % 4 == 0:
        pr = env.p_ref(env._t)
        print(f"k={k:2d} err={np.linalg.norm(env.s[0:3]-pr):.3f} "
              f"a_BC={np.round(a_bc,2)} a_PID={np.round(a_t,2)} "
              f"Δ={np.round(a_bc-a_t,2)}")
    o, _, done, info = env.step(a_bc)
    if done:
        print(f"终止 k={k}, term={info['terminated']}")
        break
