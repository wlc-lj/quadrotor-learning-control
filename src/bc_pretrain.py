# -*- coding: utf-8 -*-
"""
bc_pretrain.py —— PID 行为克隆预训练(示范引导)

动机(可直接写进汇报"方法"与"讨论"):
  纯从零的 PPO 在本任务上难以稳定收敛: 四旋翼姿态回路时间常数远小于 20ms 控制周期,
  策略在"姿态镇定 × 位置跟踪"的耦合空间里容易收敛到抖振/振荡的退化解(实测)。
  因此先用串级 PID 的示范做行为克隆(behavior cloning)给出一个物理上合理的初值,
  再用 PPO 在线微调 —— 这是示范引导强化学习(demo-guided RL)的标准做法。

产物: results/checkpoints/bc_{task}.pt  (与 PPOAgent.save 同格式, 可被 --init 加载)

用法: python bc_pretrain.py [--task circle] [--episodes 24] [--iters 3000]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import numpy as np
import torch

from pid import make_pid_policy
from ppo import PPOAgent
from quadenv import QuadEnv
from util import CKPT


def collect(task: str, episodes: int, seed: int = 0, act_noise: float = 0.09,
            dr: bool = False):
    """用 PID 采集示范数据(DAgger 式聚合)

    要点: 但人为加入
      ① 初始状态扰动(扩大初始覆盖) ② 动作噪声(使轨迹偏离后仍有正确标签)
    这样数据集覆盖"轨迹附近的一个漏斗", 缓解纯 BC 的协变量偏移问题。
    dr=True 时在域随机化环境中采集: 教师 PID 在质量漂移/电机退化/延迟/风扰下运行,
    学生网络因此见过被扰动后的状态分布, 学到对参数漂移更宽容的映射(鲁棒性关键)。
    """
    X, A = [], []
    rng = np.random.default_rng(seed)
    for ep in range(episodes):
        env = QuadEnv(task=task, seed=seed * 1000 + ep, domain_randomization=dr)
        pol = make_pid_policy(env)
        env.reset()
        # 扩大初始扰动
        env.s[0:3] += rng.uniform(-0.15, 0.15, 3)
        env.s[3:6] += rng.uniform(-0.15, 0.15, 3)
        env.s[6:8] += rng.uniform(-0.10, 0.10, 2)
        o = env._obs()
        for _ in range(env.EP_LEN):
            a = pol(o)                                  # 教师动作(标签)
            X.append(o.copy())
            A.append(a.copy())
            o, _, done, _ = env.step(np.clip(a + rng.normal(0, act_noise, 4), -1, 1))
            if done:
                break
    return np.asarray(X, np.float32), np.asarray(A, np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="all", choices=["hover", "circle", "eight", "all"])
    ap.add_argument("--episodes", type=int, default=60)
    ap.add_argument("--iters", type=int, default=6000)
    ap.add_argument("--bs", type=int, default=1024)
    ap.add_argument("--hidden", type=int, default=128)
    ap.add_argument("--dr", action="store_true", help="在域随机化环境中采集示范(鲁棒版)")
    args = ap.parse_args()

    torch.manual_seed(0)                         # 保证可复现
    np.random.seed(0)
    sfx = "_dr" if args.dr else ""

    tasks = ["hover", "circle", "eight"] if args.task == "all" else [args.task]
    for task in tasks:
        X, A = collect(task, args.episodes, dr=args.dr)
        print(f"[{task}] 示范数据 {X.shape[0]} 条, 动作范围 "
              f"[{A.min():.2f}, {A.max():.2f}]", flush=True)

        agent = PPOAgent(X.shape[1], 4, hidden=args.hidden)
        agent.norm.update(X)                     # 用示范数据标定观测标准化统计
        Xn = torch.as_tensor(agent.norm.normalize(X), dtype=torch.float32)
        At = torch.as_tensor(A)
        opt = torch.optim.Adam(agent.actor.parameters(), lr=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, args.iters)
        n = len(Xn)
        for it in range(1, args.iters + 1):
            idx = torch.randint(0, n, (args.bs,))
            pred = agent.actor(Xn[idx])
            loss = torch.nn.functional.mse_loss(pred, At[idx])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
            if it % 1000 == 0:
                # 全量评估
                with torch.no_grad():
                    full = torch.nn.functional.mse_loss(agent.actor(Xn), At)
                print(f"    it{it:5d} batch_mse={loss.item():.4f} "
                      f"full_mse={full.item():.4f}", flush=True)

        # 微调阶段的探索噪声必须很小: 实测 σ=0.165 时仅探索噪声本身就会把无人机
        # 推出可行域(回合回报 -2395), PPO 拿到的全是灾难样本 → 策略被越训越差。
        # σ=0.03 量级相当于杆量上 1.7% 的抖动, 足以提供梯度又不破坏轨迹。
        with torch.no_grad():
            agent.log_std.fill_(-3.5)
        path = CKPT / f"bc_{task}{sfx}.pt"
        agent.save(path)
        print(f"  已保存 {path}", flush=True)

        # 直接验证克隆策略(确定性)表现
        env = QuadEnv(task=task, seed=7)
        res = env.evaluate(lambda o: agent.act(o, deterministic=True), episodes=10)
        print(f"  [BC 评估] {task}: pos RMSE={res['pos_rmse']:.4f} m, "
              f"坠机率={res['term_rate']:.0%}", flush=True)


if __name__ == "__main__":
    main()
