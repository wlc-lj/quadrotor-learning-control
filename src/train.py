# -*- coding: utf-8 -*-
"""
train.py —— 统一训练入口

用法:
  python train.py --algo ppo --task circle --seed 0 --steps 1200000 [--dr] [--tag xxx]
  python train.py --algo sac --task hover --seed 0 --steps 600000
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import numpy as np
import torch

from quadenv import QuadEnv
from util import CKPT, DEVICE, MET, log_row


def device_map():
    return DEVICE


def run(args):
    # tag 需唯一编码所有变化因素, 否则不同配置会互相覆盖 checkpoint
    suffix = ""
    if args.dr:
        suffix += "_dr"
    if args.lam != 0.95:
        suffix += f"_lam{args.lam}"
    if args.ent != 1e-3:
        suffix += f"_ent{args.ent}"
    if args.init:
        suffix += "_bc"
    tag = args.tag or f"{args.algo}_{args.task}{suffix}_s{args.seed}"
    print(f"=== 训练 {tag} | 设备 {DEVICE} ===", flush=True)
    env = QuadEnv(task=args.task, seed=args.seed + 100,
                  domain_randomization=args.dr)
    t0 = time.time()

    if args.algo == "ppo":
        from ppo import PPOAgent
        agent = PPOAgent(env._obs().shape[0], 4, hidden=args.hidden,
                         lam=args.lam, ent_coef=args.ent, lr=args.lr)
        if args.init:
            agent.load(CKPT / args.init)
            print(f"  已加载初值 {args.init}(行为克隆预训练)", flush=True)
        agent.train(env, args.steps, tag)
        agent.save(CKPT / f"{tag}.pt")
        policy = lambda o: agent.act(o, deterministic=True)
    elif args.algo == "sac":
        from sac import SACAgent
        agent = SACAgent(env._obs().shape[0], 4, hidden=args.hidden)
        if args.init:
            agent.actor.load_state_dict(
                torch.load(CKPT / args.init, map_location=device_map())["actor"])
            print(f"  已加载初值 {args.init}(actor 行为克隆)", flush=True)
        agent.train(env, args.steps, tag)
        agent.save(CKPT / f"{tag}.pt")
        policy = lambda o: agent.act(o, deterministic=True)
    else:
        raise ValueError(args.algo)

    # ---- 训练后确定性评估(与训练相同的域设定) ----
    res = env.evaluate(policy, episodes=10)
    log_row(MET / f"eval_{tag}.csv",
            dict(tag=tag, algo=args.algo, task=args.task, dr=int(args.dr),
                 seed=args.seed, steps=args.steps,
                 pos_rmse=round(res["pos_rmse"], 4),
                 mean_err=round(res["mean_err"], 4),
                 term_rate=res["term_rate"],
                 wall_s=round(time.time() - t0, 1)))
    print(f"[评估] {tag}: pos RMSE={res['pos_rmse']:.4f} m, "
          f"坠机率={res['term_rate']:.0%}, 总耗时 {time.time() - t0:.0f}s",
          flush=True)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--algo", choices=["ppo", "sac"], required=True)
    ap.add_argument("--task", choices=["hover", "circle", "eight"], default="hover")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--steps", type=int, default=800000)
    ap.add_argument("--dr", action="store_true", help="域随机化训练")
    ap.add_argument("--lam", type=float, default=0.95, help="GAE λ(消融)")
    ap.add_argument("--ent", type=float, default=1e-3, help="熵系数(消融)")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--init", default=None,
                    help="初值 checkpoint 文件名(如 bc_circle.pt), 用于行为克隆预热")
    ap.add_argument("--hidden", type=int, default=128, help="MLP 隐层宽度")
    ap.add_argument("--lr", type=float, default=3e-4, help="学习率")
    args = ap.parse_args()
    run(args)
