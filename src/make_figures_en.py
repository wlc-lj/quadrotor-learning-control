# -*- coding: utf-8 -*-
"""make_figures_en.py —— English versions of all report figures (300 dpi)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from pid import make_pid_policy
from ppo import PPOAgent
from quadenv import QuadEnv
from util import CKPT, MET, ROOT

FIG = ROOT / "results" / "figures_en"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica"],
    "font.family": "sans-serif",
    "axes.unicode_minus": False,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 10.5,
    "mathtext.fontset": "dejavusans",
})
C_PID, C_BC, C_PPO, C_DR = "#1f3b66", "#c00000", "#e08a1e", "#2e8b57"

# 中文场景名 -> 英文标签
SCN = {
    "标称": "Nominal",
    "质量+20%": "Mass +20%",
    "质量-20%": "Mass -20%",
    "电机效率0.85": "Motor gain 0.85",
    "电机不均": "Uneven motors",
    "延迟60ms": "Delay 60 ms",
    "IMU噪声0.05": "IMU noise 0.05",
    "风扰": "Wind gust",
}
ORDER = ["标称", "质量+20%", "质量-20%", "电机效率0.85", "电机不均",
         "延迟60ms", "IMU噪声0.05", "风扰"]


def load_agent(name, obs_dim=21):
    p = CKPT / name
    return PPOAgent(obs_dim, 4, hidden=128).load(p) if p.exists() else None


def gpath(n):
    return FIG / n


# ---------------------------------------------------------------- Fig 1
def fig1():
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 11); ax.set_ylim(0, 5.2); ax.axis("off")

    def box(x, y, w, h, t, fc, tc="white", fs=9.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                                    fc=fc, ec="none"))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center",
                color=tc, fontsize=fs, weight="bold")

    def arr(x1, y1, x2, y2, t=""):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=16, lw=1.6, color="#555"))
        if t:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.16, t, ha="center",
                    fontsize=9, color="#555")

    ax.text(0.2, 4.85, "Hierarchical control stack (same as PX4 / ArduPilot)",
            fontsize=13, weight="bold", color="#1f3b66")
    box(0.3, 3.2, 2.6, 0.95, "Outer guidance law\n50 Hz (what we learn)", C_PID)
    box(3.35, 3.2, 2.3, 0.95, "Attitude solve\nroll/pitch setpoints", "#3a5a86")
    box(6.1, 3.2, 2.2, 0.95, "Attitude loop\nrate setpoint", "#54718d")
    box(8.75, 3.2, 2.0, 0.95, "Rate loop\ntorque", "#6b8ba8")
    box(8.75, 1.6, 2.0, 0.9, "Mixing\n4 motor thrusts", "#8aa6bf")
    box(6.1, 1.6, 2.2, 0.9, "6-DoF rigid\nbody dynamics", "#a8bfd4", tc="#1a2b3c")
    box(3.35, 1.6, 2.3, 0.9, "State observation\n(21-D)", "#c5d3e8", tc="#1a2b3c")

    arr(2.9, 3.67, 3.35, 3.67)
    arr(5.65, 3.67, 6.1, 3.67)
    arr(8.3, 3.67, 8.75, 3.67)
    arr(9.75, 3.2, 9.75, 2.5, "200 Hz")
    arr(8.75, 2.05, 8.3, 2.05)
    arr(6.1, 2.05, 5.65, 2.05)
    arr(3.35, 2.05, 2.9, 2.05, "state feedback")
    ax.text(3.12, 4.52, "action = (collective thrust, roll setpoint, pitch setpoint, yaw-rate setpoint)",
            ha="center", fontsize=8.6, color="#666")

    ax.text(0.3, 0.95, "Outer plant = first-order attitude lag (tau ~ 167 ms) + translational double integrator",
            fontsize=10, color=C_BC)
    ax.text(0.3, 0.5, "The 200 Hz inner loop is shared by PID and the learned policy, so any gap is attributable to the guidance law",
            fontsize=10, color="#555")
    fig.tight_layout()
    fig.savefig(gpath("fig1_architecture.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 2
def fig2():
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.1))
    for ax, task, title in zip(axes, ["hover", "circle", "eight"],
                               ["Hover", "Circle (R = 0.8 m, T = 6 s)",
                                "Figure-8 (Lissajous 2:1, T = 10 s)"]):
        env = QuadEnv(task=task, seed=7)
        tr = env.evaluate(make_pid_policy(env), episodes=1)["trajectories"][0]
        ts = np.arange(len(tr)) * env.dt
        ref = np.array([env.p_ref(t) for t in ts])
        ax.plot(ref[:, 0], ref[:, 1], "--", color="#999", lw=1.6, label="Reference")
        ax.plot(tr[:, 0], tr[:, 1], color=C_PID, lw=1.9, label="PID actual")
        ax.scatter([tr[0, 0]], [tr[0, 1]], c="k", s=24, zorder=5)
        ax.set_title(title, fontsize=11, weight="bold")
        ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
        ax.axis("equal"); ax.legend(fontsize=8.5, loc="best")
        if task == "hover":
            ax.set_xlim(-0.35, 0.35); ax.set_ylim(-0.35, 0.35)
    fig.suptitle("Three tracking tasks and what a classical PID achieves (top view)",
                 fontsize=12.5, weight="bold")
    fig.tight_layout()
    fig.savefig(gpath("fig2_tasks.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 3
def fig3():
    ag = load_agent("bc_circle.pt")
    if ag is None:
        return
    env = QuadEnv(task="circle", seed=3)
    obs = []
    for _ in range(6):
        o = env.reset()
        for _ in range(env.EP_LEN):
            obs.append(o)
            o, _, d, _ = env.step(ag.act(o, deterministic=True))
            if d:
                break
    O = np.asarray(obs)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.8))
    axes[0].hist(np.linalg.norm(O[:, 0:2], axis=1) * 100, bins=45,
                 color=C_PID, alpha=0.85)
    axes[0].set_title("Horizontal position error  |e_xy| (cm)", fontsize=10.5)
    axes[1].hist(O[:, 5] * 100, bins=45, color=C_BC, alpha=0.85)
    axes[1].set_title("Vertical velocity error  e_vz (cm/s)", fontsize=10.5)
    axes[2].hist(np.rad2deg(O[:, 6]), bins=45, color=C_DR, alpha=0.85)
    axes[2].set_title("Roll angle  phi (deg)", fontsize=10.5)
    for a in axes:
        a.set_ylabel("count")
    fig.suptitle("Observation statistics in the circle task: three orders of magnitude, and clearly multi-modal",
                 fontsize=11.5, weight="bold")
    fig.tight_layout()
    fig.savefig(gpath("fig3_data_dist.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 4
def fig4():
    df = pd.read_csv(MET / "main_results.csv")
    algos = ["PID", "BC", "PPO"]
    colors = {"PID": C_PID, "BC": C_BC, "PPO": C_PPO}
    tasks = ["hover", "circle", "eight"]
    names = ["Hover", "Circle", "Figure-8"]
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    w = 0.26
    for i, algo in enumerate(algos):
        vals, terms = [], []
        for t in tasks:
            row = df[(df.task == t) & (df.algo == algo)]
            vals.append(float(row.pos_rmse.iloc[0]) if len(row) else np.nan)
            terms.append(float(row.term_rate.iloc[0]) if len(row) else np.nan)
        x = np.arange(len(tasks)) + (i - 1) * w
        bars = ax.bar(x, vals, w, label=algo, color=colors[algo], alpha=0.9)
        for b, v, tm in zip(bars, vals, terms):
            if np.isnan(v):
                continue
            lab = f"{v:.3f}"
            if tm > 0:
                lab += f"\ncrash {int(tm*100)}%"
            ax.text(b.get_x() + b.get_width() / 2, v * 1.12, lab,
                    ha="center", fontsize=8.4,
                    color=C_BC if tm > 0 else "#333")
    ax.set_yscale("log")
    ax.set_ylim(0.003, 3.2)
    ax.set_xticks(np.arange(len(tasks))); ax.set_xticklabels(names)
    ax.set_ylabel("Position RMSE (m, log scale)")
    ax.set_title("Tracking accuracy on three tasks (lower is better)",
                 fontsize=12, weight="bold")
    ax.legend()
    fig.tight_layout()
    fig.savefig(gpath("fig4_main_comparison.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 5
def fig5():
    ag = load_agent("bc_circle.pt")
    if ag is None:
        return
    fig, ax = plt.subplots(figsize=(6.4, 6.0))
    env = QuadEnv(task="circle", seed=7)
    tr_pid = env.evaluate(make_pid_policy(env), episodes=1)["trajectories"][0]
    env2 = QuadEnv(task="circle", seed=7)
    tr_bc = env2.evaluate(lambda o: ag.act(o, deterministic=True), 1)["trajectories"][0]
    ts = np.arange(len(tr_pid)) * env.dt
    ref = np.array([env.p_ref(t) for t in ts])
    ax.plot(ref[:, 0], ref[:, 1], "--", color="#aaa", lw=2.2, label="Reference")
    ax.plot(tr_pid[:, 0], tr_pid[:, 1], color=C_PID, lw=1.8, label="Cascaded PID")
    ax.plot(tr_bc[:, 0], tr_bc[:, 1], color=C_BC, lw=1.8, label="Behavior cloning")
    ax.axis("equal"); ax.legend()
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    ax.set_title("Circle task: trajectory comparison (top view)",
                 fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(gpath("fig5_trajectory.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 6
def fig6():
    df = pd.read_csv(MET / "robust_results.csv")
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 4.6))
    im = None
    for ax, task, title in zip(axes, ["hover", "circle"],
                               ["Hover task", "Circle task"]):
        pv = (df[df.task == task]
              .pivot(index="scenario", columns="algo", values="pos_rmse"))
        cols = [c for c in ["PID", "BC", "BC-DR"] if c in pv.columns]
        pv = pv[cols]
        pv = pv.reindex([s for s in ORDER if s in pv.index])
        im = ax.imshow(np.log10(pv.values + 1e-3), cmap="RdYlGn_r",
                       aspect="auto", vmin=-2.5, vmax=0.2)
        ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, fontsize=10)
        ax.set_yticks(range(len(pv)))
        ax.set_yticklabels([SCN[s] for s in pv.index], fontsize=9.5)
        for i in range(len(pv)):
            for j in range(len(cols)):
                v = pv.values[i, j]
                ax.text(j, i, f"{v:.3f}", ha="center", va="center",
                        fontsize=9, color="white" if v > 0.25 else "#222")
        ax.set_title(f"{title}: position RMSE (m) under 8 single-factor shifts",
                     fontsize=11, weight="bold")
        ax.grid(False)
    if im is not None:
        fig.colorbar(im, ax=axes, fraction=0.025, pad=0.02, label="log10(RMSE)")
    fig.suptitle("Robustness matrix: out-of-distribution generalization",
                 fontsize=12.5, weight="bold", y=1.02)
    fig.subplots_adjust(wspace=0.42)
    fig.savefig(gpath("fig6_robustness.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 7
def fig7():
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0))
    for ax, tag, title in zip(axes, ["sigma_hover", "sigma_circle"],
                              ["Hover: PPO fine-tunes stably from BC init",
                               "Circle: PPO fine-tuning diverges"]):
        p = MET / f"train_{tag}.csv"
        if not p.exists():
            continue
        d = pd.read_csv(p)
        ax2 = ax.twinx()
        ax.plot(d.steps / 1000, d.pos_err, color=C_BC, lw=2, label="Position error")
        ax2.plot(d.steps / 1000, d.ep_ret, color=C_PID, lw=1.6, ls="--",
                 label="Episode return")
        ax.set_xlabel("Environment steps (x1000)")
        ax.set_ylabel("Position error (m)", color=C_BC)
        ax2.set_ylabel("Episode return", color=C_PID)
        ax.set_title(title, fontsize=10.5, weight="bold")
        ax.tick_params(axis="y", colors=C_BC)
        ax2.tick_params(axis="y", colors=C_PID)
    fig.suptitle("PPO fine-tuning starting from a behavior-cloning policy",
                 fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(gpath("fig7_ppo_curves.png"), bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig 8
def fig8():
    rng = np.random.default_rng(0)
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.5))
    axes[0].hist(rng.uniform(0.8, 1.2, 20000), bins=40, color=C_PID, alpha=0.85)
    axes[0].set_title("Mass  m/m0 ~ U[0.8, 1.2]", fontsize=10.5)
    axes[1].hist(rng.uniform(0.75, 1.05, 20000), bins=40, color=C_BC, alpha=0.85)
    axes[1].set_title("Motor gain  k ~ U[0.75, 1.05]", fontsize=10.5)
    axes[2].hist(rng.integers(0, 4, 20000), bins=[-0.5, 0.5, 1.5, 2.5, 3.5],
                 color=C_DR, alpha=0.85, rwidth=0.7)
    axes[2].set_xticks([0, 1, 2, 3])
    axes[2].set_xticklabels(["0 ms", "20 ms", "40 ms", "60 ms"])
    axes[2].set_title("Control delay", fontsize=10.5)
    for a in axes:
        a.set_ylabel("count")
    fig.suptitle("Domain randomization: parameter distributions seen during training",
                 fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(gpath("fig8_dr_dist.png"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    for f in [fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8]:
        try:
            f()
            print(f"  {f.__name__} ok")
        except Exception as e:
            print(f"  {f.__name__} FAILED: {type(e).__name__}: {e}")
    print(f"\nEnglish figures -> {FIG}")
