# -*- coding: utf-8 -*-
"""
evaluate.py —— 统一评估: 主对比表 + 鲁棒性矩阵

产出:
  results/metrics/main_results.csv   3 任务 × {PID, BC, PPO} 的位置 RMSE / 坠机率
  results/metrics/robust_results.csv 8 种单因素扰动 × {PID, BC, BC-DR}
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import pandas as pd

from pid import make_pid_policy
from ppo import PPOAgent
from quadenv import QuadEnv
from util import CKPT, MET

TASKS = ["hover", "circle", "eight"]

# 8 种单因素扰动(评估用确定性固定值)
SCENARIOS = [
    ("标称", {}),
    ("质量+20%", dict(mass=1.2)),
    ("质量-20%", dict(mass=0.8)),
    ("电机效率0.85", dict(kmot=[0.85] * 4)),
    ("电机不均", dict(kmot=[0.85, 1.0, 0.85, 1.0])),
    ("延迟60ms", dict(delay=3)),
    ("IMU噪声0.05", dict(gyro_sigma=0.05)),
    ("风扰", dict(wind=[1.2, 0.6, 0.3])),
]


def load_agent(path, obs_dim):
    if not path.exists():
        return None
    return PPOAgent(obs_dim, 4, hidden=128).load(path)


def run_one(task, preset, factory, episodes=10, seed=7):
    """factory(env) -> policy; PID 需要绑定到真正的评估 env(读 env._t 做前馈)"""
    env = QuadEnv(task=task, seed=seed, preset=preset)
    res = env.evaluate(factory(env), episodes=episodes)
    return res["pos_rmse"], res["term_rate"]


def main():
    obs_dim = QuadEnv(task="hover", seed=0)._obs().shape[0]

    bc = {t: load_agent(CKPT / f"bc_{t}.pt", obs_dim) for t in TASKS}
    bc_dr = {t: load_agent(CKPT / f"bc_{t}_dr.pt", obs_dim) for t in TASKS}
    ppo = {t: load_agent(CKPT / f"sigma_{t}.pt", obs_dim) for t in TASKS}

    # ---------------- 主对比 ----------------
    rows = []
    for task in TASKS:
        r, tr = run_one(task, {}, make_pid_policy)
        rows.append(dict(task=task, algo="PID", pos_rmse=round(r, 4), term_rate=tr))
        if bc[task] is not None:
            r, tr = run_one(task, {}, lambda e, a=bc[task]: (lambda o: a.act(o, deterministic=True)))
            rows.append(dict(task=task, algo="BC", pos_rmse=round(r, 4), term_rate=tr))
        if ppo[task] is not None:
            r, tr = run_one(task, {}, lambda e, a=ppo[task]: (lambda o: a.act(o, deterministic=True)))
            rows.append(dict(task=task, algo="PPO", pos_rmse=round(r, 4), term_rate=tr))
    main_df = pd.DataFrame(rows)
    main_df.to_csv(MET / "main_results.csv", index=False, encoding="utf-8")
    print("\n===== 主对比(位置 RMSE / m) =====")
    print(main_df.pivot(index="task", columns="algo", values="pos_rmse").to_string())
    print("\n===== 主对比(坠机率) =====")
    print(main_df.pivot(index="task", columns="algo", values="term_rate").to_string())

    # ---------------- 鲁棒性矩阵 ----------------
    rows = []
    for task in ["hover", "circle"]:
        for name, preset in SCENARIOS:
            r, tr = run_one(task, preset, make_pid_policy)
            rows.append(dict(task=task, scenario=name, algo="PID",
                             pos_rmse=round(r, 4), term_rate=tr))
            if bc[task] is not None:
                r, tr = run_one(task, preset,
                                lambda e, a=bc[task]: (lambda o: a.act(o, deterministic=True)))
                rows.append(dict(task=task, scenario=name, algo="BC",
                                 pos_rmse=round(r, 4), term_rate=tr))
            if bc_dr[task] is not None:
                r, tr = run_one(task, preset,
                                lambda e, a=bc_dr[task]: (lambda o: a.act(o, deterministic=True)))
                rows.append(dict(task=task, scenario=name, algo="BC-DR",
                                 pos_rmse=round(r, 4), term_rate=tr))
    rob_df = pd.DataFrame(rows)
    rob_df.to_csv(MET / "robust_results.csv", index=False, encoding="utf-8")
    for task in ["hover", "circle"]:
        print(f"\n===== 鲁棒性矩阵: {task} (RMSE / m) =====")
        print(rob_df[rob_df.task == task]
              .pivot(index="scenario", columns="algo", values="pos_rmse").to_string())


if __name__ == "__main__":
    main()
