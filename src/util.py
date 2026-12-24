# -*- coding: utf-8 -*-
"""util.py —— 共享工具: 观测归一化 / MLP 构建 / 结果日志"""
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parent.parent
MET = ROOT / "results" / "metrics"
CKPT = ROOT / "results" / "checkpoints"
for d in (MET, CKPT):
    d.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class RunningNorm:
    """在线均值/方差归一化(Welford 增量更新), 用于 PPO 观测标准化"""

    def __init__(self, dim, clip=5.0):
        self.mean = np.zeros(dim, dtype=np.float32)
        self.var = np.ones(dim, dtype=np.float32)
        self.count = 1e-4
        self.clip = clip

    def update(self, x):
        x = np.asarray(x, dtype=np.float32)
        batch = x.shape[0]
        bm, bv = x.mean(0), x.var(0)
        delta = bm - self.mean
        tot = self.count + batch
        self.mean += delta * batch / tot
        m_a = self.var * self.count
        m_b = bv * batch
        m2 = m_a + m_b + delta ** 2 * self.count * batch / tot
        self.var = m2 / tot
        self.count = tot

    def normalize(self, x):
        x = (np.asarray(x, dtype=np.float32) - self.mean) / np.sqrt(self.var + 1e-8)
        return np.clip(x, -self.clip, self.clip)

    def state_dict(self):
        return dict(mean=self.mean, var=self.var, count=self.count)

    def load_state_dict(self, d):
        self.mean, self.var, self.count = d["mean"], d["var"], d["count"]


def build_mlp(obs_dim: int, act_dim: int, hidden=64, out=None) -> nn.Module:
    """tanh 激活 MLP; out='policy' 输出均值, 其他为值函数标量头"""
    layers = [nn.Linear(obs_dim, hidden), nn.Tanh(),
              nn.Linear(hidden, hidden), nn.Tanh()]
    if out == "policy":
        layers.append(nn.Linear(hidden, act_dim))
    elif out == "value":
        layers.append(nn.Linear(hidden, 1))
    else:
        raise ValueError(out)
    net = nn.Sequential(*layers)
    for m in net.modules():
        if isinstance(m, nn.Linear):
            nn.init.orthogonal_(m.weight, gain=np.sqrt(2))
            nn.init.zeros_(m.bias)
    # 输出层小增益初始化(初始策略接近均值油门, 稳定探索)
    last = net[-1]
    nn.init.orthogonal_(last.weight, gain=0.01)
    return net


def log_row(csv_path, row: dict):
    """追加一行 CSV 日志(存在则续写表头去重)"""
    import csv
    new = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new:
            w.writeheader()
        w.writerow(row)
