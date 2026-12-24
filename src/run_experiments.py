# -*- coding: utf-8 -*-
"""
run_experiments.py —— 实验矩阵并行编排(3 进程并发, 每进程 2 线程)

阶段1 主对比: 3 任务 × {PPO, SAC} × 3 种子
阶段2 消融:   GAE λ∈{0.90,0.99} / 熵系数∈{0,0.01} (circle)
阶段3 域随机化训练(鲁棒性实验 RL 侧)
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

SRC = Path(__file__).parent
PY = sys.executable
TRAIN = SRC / "train.py"
MAX_PARALLEL = 3

ENV = dict(os.environ)
ENV["KMP_DUPLICATE_LIB_OK"] = "TRUE"
ENV["OMP_NUM_THREADS"] = "2"
ENV["MKL_NUM_THREADS"] = "2"


def job(args, desc):
    t0 = time.time()
    r = subprocess.run([PY, str(TRAIN)] + args, cwd=str(SRC), env=ENV,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    dt = time.time() - t0
    ok = r.returncode == 0
    tail = (r.stdout or "").strip().splitlines()[-1:]
    print(f"[{'OK ' if ok else 'FAIL'}] {desc}  ({dt:.0f}s)\n      " +
          "\n      ".join(tail), flush=True)
    if not ok:
        print(f"      stderr: {(r.stderr or '')[-500:]}", flush=True)
    return ok


def run_batch(jobs, name):
    print(f"\n{'=' * 70}\n{name}: {len(jobs)} 个任务, 并发 {MAX_PARALLEL}\n{'=' * 70}",
          flush=True)
    ok = True
    with ThreadPoolExecutor(MAX_PARALLEL) as ex:
        futs = {ex.submit(job, a, d): d for a, d in jobs}
        for f in as_completed(futs):
            ok &= f.result()
    return ok


def main():
    t0 = time.time()

    # ---------- 阶段1: 主对比 ----------
    j1 = []
    for task in ["hover", "circle", "eight"]:
        for seed in [0, 1, 2]:
            j1.append((["--algo", "ppo", "--task", task, "--seed", str(seed),
                        "--steps", "300000"], f"PPO {task} s{seed}"))
    for task in ["hover", "circle", "eight"]:
        for seed in [0, 1, 2]:
            j1.append((["--algo", "sac", "--task", task, "--seed", str(seed),
                        "--steps", "300000"], f"SAC {task} s{seed}"))
    ok1 = run_batch(j1, "阶段1 主对比(PPO/SAC × 3任务 × 3种子)")

    # ---------- 阶段2: 消融 (circle) ----------
    j2 = [
        (["--algo", "ppo", "--task", "circle", "--seed", "0",
          "--steps", "300000", "--lam", "0.90"], "消融 GAE λ=0.90"),
        (["--algo", "ppo", "--task", "circle", "--seed", "0",
          "--steps", "300000", "--lam", "0.99"], "消融 GAE λ=0.99"),
        (["--algo", "ppo", "--task", "circle", "--seed", "0",
          "--steps", "300000", "--ent", "0.0"], "消融 熵系数=0"),
        (["--algo", "ppo", "--task", "circle", "--seed", "0",
          "--steps", "300000", "--ent", "0.01"], "消融 熵系数=0.01"),
        (["--algo", "ppo", "--task", "circle", "--seed", "0",
          "--steps", "300000", "--dr"], "域随机化训练(circle)"),
    ]
    ok2 = run_batch(j2, "阶段2 消融 + 域随机化")

    print(f"\n全部完成, 总耗时 {(time.time() - t0) / 60:.1f} 分钟, "
          f"状态: {'成功' if (ok1 and ok2) else '存在失败项'}", flush=True)


if __name__ == "__main__":
    main()
