# -*- coding: utf-8 -*-
"""smoke_pid.py —— PID 基线冒烟: 三个任务 + 域随机化鲁棒性预览"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import numpy as np

from quadenv import QuadEnv
from pid import make_pid_policy

if __name__ == "__main__":
    # 1. 标称条件三个任务
    for task in ["hover", "circle", "eight"]:
        env = QuadEnv(task=task, seed=3)
        policy = make_pid_policy(env)
        res = env.evaluate(policy, episodes=5)
        print(f"PID {task:8s}: pos RMSE = {res['pos_rmse']:.4f} m, "
              f"坠机率 = {res['term_rate']:.0%}")

    # 2. 鲁棒性预览: 固定扰动下 PID 表现(电机退化 20%)
    print("\n--- 扰动预览: 电机效率退化 ---")
    presets = {"标称": {}, "电机退化": {"kmot": [0.85, 0.85, 0.85, 0.85]},
               "延迟3步(60ms)": {"delay": 3}, "风扰": {"wind": [1.0, 0.5, 0.2]}}
    for name, p in presets.items():
        env = QuadEnv(task="hover", seed=3, preset=p)
        policy = make_pid_policy(env)
        res = env.evaluate(policy, episodes=3)
        print(f"PID hover [{name:12s}]: pos RMSE = {res['pos_rmse']:.4f} m, "
              f"坠机率 = {res['term_rate']:.0%}")
