# Learning-Based Trajectory Tracking Control for a Quadrotor

Machine Learning course project · Self-built 6-DoF flight simulator · Behavior Cloning + DAgger as the main line, PPO as the end-to-end RL control

Repository: <https://github.com/wlc-lj/quadrotor-learning-control>

---

## 1. Research Questions

A quadrotor is a typical under-actuated, strongly nonlinear, fast-dynamics system: four thrust inputs must control six degrees of freedom, so horizontal motion is produced only indirectly by tilting first. In addition, the mass changes with the payload, the four motors degrade at different rates, and the command chain introduces tens of milliseconds of delay. The industrial standard, a cascaded PID controller, performs very well under nominal conditions but is sensitive to parameter drift.

This project answers four questions:

1. Can a learning method learn the guidance law for quadrotor trajectory tracking?
2. How accurate is it compared with a hand-tuned cascaded PID?
3. How robust is it under parameter drift (mass / motor efficiency / delay / noise / wind)?
4. Can end-to-end reinforcement learning (PPO) work in this setting?

**Summary of findings:** imitation learning matches the PID on hover (4.8 mm) and stays within a factor of three on the dynamic tasks; it does not surpass its teacher in robustness; and end-to-end PPO does not converge on the dynamic tasks. These negative / neutral results are informative in themselves; see Section 7 of the report for the three-level analysis (information structure, data coverage, objective mismatch).

---

## 2. Methods: Three Routes

| Route | Method | Training signal | Role |
|---|---|---|---|
| 1 | Cascaded PD + acceleration / yaw-rate feedforward | Hand tuning | Baseline and **teacher** for imitation learning |
| 2 | **Behavior Cloning (BC) + DAgger-style data aggregation** | Teacher actions (supervised) | **Main method** |
| 2' | BC-DR (demonstrations collected under domain randomization) | Same | Robustness variant |
| 3 | PPO (implemented from scratch) | Reward | End-to-end RL control |

Key points:

- **Hierarchical interface**: the environment contains a 200 Hz inner loop (attitude loop + rate loop + motor mixer); the 50 Hz outer guidance law is the only learned component. The action is a 4-D stick command (collective thrust coefficient, desired roll/pitch angles, desired yaw rate), with the same semantics as PX4 radio commands. PID and learned policies share the identical inner loop, so any difference in performance is attributable to the guidance law.
- **DAgger rather than plain BC**: during data collection the initial state is perturbed by up to ±0.15 m and Gaussian action noise of 0.09 is injected, so that "what to do after drifting" also receives correct labels. This addresses the covariate shift of plain BC.
- **PPO, SAC and BC are all implemented from scratch in PyTorch**; no library such as stable-baselines3 or RLlib is used.

---

## 3. Data Characteristics (Self-Built Simulator, No External Dataset)

- **Observation (21-D)**: position error (3), velocity error (3), Euler angles (3), body rates / 5 (3), yaw error (1), reference yaw rate (1), reference velocity (3), previous action (4).
- **Action (4-D, in [-1, 1])**: collective thrust `T = m0·g·(1 + 0.8·a0)`; desired roll/pitch `0.5·a[1:3]` rad; desired yaw rate `1.5·a3` rad/s.
- **Control rates**: 50 Hz outer loop / 200 Hz inner loop (4 substeps), RK4 integration, first-order motor lag of 20 ms.
- **Physical parameters**: m = 1.0 kg, I = diag(1.3e-2, 1.3e-2, 2.4e-2) kg·m², arm length 0.16 m, maximum thrust 6 N per motor.
- **Tasks**: hover (fixed point) / circle (R = 0.8 m, T = 6 s) / eight (Lissajous 2:1, A = 0.8 m, T = 10 s).
- **Domain randomization**: mass U[0.8, 1.2] kg; motor efficiency U[0.75, 1.05] (independent per motor); delay 0–60 ms; IMU noise σ = 0.02; position noise 0.01 m; wind ±1.5 N (Ornstein–Uhlenbeck process, correlation time 0.8 s).
- **Open-loop instability (empirical)**: a random policy survives only 11 steps (0.22 s) on average before crashing.

---

## 4. Repository Structure

```
drone_rl/
├── src/
│   ├── quadenv.py         6-DoF quadrotor dynamics (hierarchical inner loop, 21-D observation, 3 tasks, domain randomization)
│   ├── pid.py             cascaded guidance law (position PD + acceleration feedforward -> dual-vector attitude -> stick commands)
│   ├── bc_pretrain.py     behavior cloning + DAgger-style aggregation (main method)
│   ├── ppo.py             PPO from scratch (CLIP / GAE / tanh-squashed Gaussian / cached observation normalization)
│   ├── sac.py             SAC from scratch (twin Q / automatic temperature / reparameterization)
│   ├── util.py            MLP builder / RunningNorm / logging / path constants
│   ├── train.py           unified training entry (--algo --task --dr --init ...)
│   ├── evaluate.py        main comparison table + 8-scenario robustness matrix
│   ├── make_figures.py    8 Chinese report figures
│   ├── make_figures_en.py 8 English figures (written to results/figures_en/)
│   ├── ppt_gen.py         Chinese PPT generation
│   ├── ppt_gen_en.py      English PPT generation (speaker notes in each slide)
│   └── smoke_pid.py       PID smoke test on the three tasks and perturbations
├── results/
│   ├── metrics/           main_results.csv / robust_results.csv / train_*.csv
│   ├── checkpoints/       bc_*.pt (nominal) / bc_*_dr.pt (domain-randomized) / sigma_*.pt (PPO fine-tuning)
│   ├── figures/           fig1–fig8 PNG (300 dpi, Chinese labels)
│   └── figures_en/        fig1–fig8 PNG (300 dpi, English labels)
├── Project_Report_EN.docx English course report (Word)
├── Project_Report_EN.pdf  English course report (LaTeX-compiled PDF, 8 pages)
├── Project_Report_EN.tex  LaTeX source (compile with pdflatex; figures read from results/figures_en/)
├── Quadrotor_Tracking_5min_EN.pptx  English presentation (speaker notes included)
├── SCRIPT_EN.md           English script + Q&A preparation + timing plan
└── README.md / README_zh.md  Project documentation (English / Chinese)
```

---

## 5. How to Reproduce

```powershell
$env:KMP_DUPLICATE_LIB_OK = "TRUE"   # required, otherwise OMP Error #15 aborts the process
$env:PYTHONIOENCODING = "utf-8"
Set-Location "D:\机器学习项目\drone_rl\src"
$py = "D:\miniconda3\envs\torch_env\python.exe"

# 1) Train behavior cloning (nominal / domain-randomized), about 2 minutes per task
& $py bc_pretrain.py --task all
& $py bc_pretrain.py --task all --dr

# 2) Evaluate: main comparison + robustness matrix
& $py evaluate.py

# 3) Figures and PPT
& $py make_figures.py
& $py make_figures_en.py
& $py ppt_gen_en.py

# PPO control (optional, slow)
& $py train.py --algo ppo --task circle --seed 0 --steps 80000 --init bc_circle.pt --hidden 128 --lr 3e-4 --ent 1e-3 --tag sigma_circle
```

Dependencies: Python 3.10, torch 2.5.0, numpy, pandas, matplotlib, python-pptx, pillow.
The networks are small (21 -> 128 -> 128 -> 4); CPU training is faster than GPU training. Tested on an i5-11400H + RTX 3050 Ti laptop.

---

## 6. Main Results

### Main comparison (position RMSE in m, 10 episodes, seed = 7)

| Task | PID | BC | PPO | Crash rate (PID / BC / PPO) |
|---|---|---|---|---|
| hover | 0.0048 | 0.0048 | 0.0642 | 0% / 0% / 0% |
| circle | 0.0240 | 0.0721 | 1.7775 | 0% / 0% / 100% |
| eight | 0.0260 | 0.0305 | 0.5459 | 0% / 0% / 100% |

### Robustness (hover, position RMSE in m)

| Scenario | PID | BC | BC-DR |
|---|---|---|---|
| nominal | 0.0048 | 0.0048 | 0.0133 |
| mass +20% | 0.4480 | 0.3677 | 0.4816 |
| mass -20% | 0.4472 | 0.9259 | 0.4499 |
| motor gain 0.85 | 0.3956 | 0.3764 | 0.4142 |
| uneven motors | 0.1991 | 0.4880 | 0.1991 |
| delay 60 ms | 0.0048 | 0.0048 | 0.0133 |
| IMU noise 0.05 | 0.0040 | 0.0041 | 0.0126 |
| wind gust | 1.2776 | 1.0421 | 1.1710 |

Full tables, including the circle robustness matrix, are in `results/metrics/` and in the report.

### Four conclusions

1. **Feasibility**: BC trains a neural guidance law from scratch that matches the PID on hover (4.8 mm RMSE) with zero crashes.
2. **Accuracy boundary**: on the dynamic tasks BC is within a factor of three of the PID, and the gap does not shrink with more training — it is limited by action-level supervision.
3. **Robustness boundary**: under mass / motor perturbations BC degrades more than the PID (up to 2.5 times), confirming that imitation learning inherits but does not surpass its teacher; BC-DR helps in some scenarios but is not better overall.
4. **Difficulty of end-to-end RL**: PPO converges on hover (0.064 m) but diverges on circle/eight (100% crash rate). The cause is structural: a narrow feasible region + a 20 ms control period + on-policy exploration.

---

## 7. Pitfalls We Hit (and Fixes)

| Problem | Symptom | Fix |
|---|---|---|
| Misaligned observation-normalization statistics | PPO ratio is not 1 from the first step; clipped objective invalid | Normalize and cache at sampling time; update statistics from raw observations separately |
| Initial state not on the reference trajectory | circle starts with a 0.9 m position step -> immediate flip | Reset on the reference trajectory (position ±0.05, velocity ±0.02) |
| Inertia three times too small | torque authority 427 rad/s², 8.5 rad/s change in one step | Changed to diag(1.3e-2, 1.3e-2, 2.4e-2) |
| Wind OU process not gated by the switch | random wind still injected in nominal conditions; zero action drifts to -3 m | Added a wind_on check; PID hover error improved by 10x |
| Exploration noise too large | σ = 0.165 -> ±11° attitude jitter, return -2899 | Lowered log_std to -3.5 (σ ≈ 0.03) |
| Policy learned an alternating bang-bang action | action sign flips every 20 ms, mean torque ≈ 0 | Added action smoothness penalty -0.05·|Δu|² |
| Pure proportional yaw has steady-state error | circle needs 1.05 rad/s yaw, producing a 0.47 rad lag | Added yawrate_ref feedforward to the observation |
| PID closure bound to the wrong env in evaluation | feedforward disabled, circle gives 0.254 instead of 0.0247 | Pass factory(env) and construct inside run_one |

Other routes ruled out: PyBullet / gym-pybullet-drones cannot be installed on Windows; PPO directly learning motor throttle or angular-rate commands crashes 100% on circle/eight; PPO trained from scratch did not converge in any configuration.