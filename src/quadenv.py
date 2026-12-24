# -*- coding: utf-8 -*-
"""
quadenv.py —— 自研四旋翼无人机动力学仿真环境(纯 NumPy, 无外部依赖)

动力学模型(标准六自由度刚体模型, 见 Beard & McLain《Small Unmanned Aircraft》):
  状态 s = [p(3), v(3), φ,θ,ψ, ω(3)]  共12维  (+4维电机推力内部状态)
    p: 位置(m, 世界系)   v: 速度(m/s)   (φ,θ,ψ): 欧拉角姿态   ω: 机体角速度(rad/s)
  动作 u = [u1..u4] ∈ [0,1]^4: 四个电机的归一化油门指令(50Hz)
  每电机产生推力 f_i = fmax · k_i · u_i (kᵢ 为电机效率系数, 可模拟老化退化)

动力学方程:
  平动:  p̈ = R(φ,θ,ψ)·[0,0,Σfᵢ]ᵀ/m - g·e_z - k_v·v + w/m
  转动:  I·ω̇ = τ - ω×(Iω),  τ = Σ rᵢ×(fᵢ·e_z) + [反扭矩项 k_t(f1-f2+f3-f4)]
  电机:  ḟᵢ = (f_i^cmd - f_i)/τ_m   (一阶惯性环节, 模拟电机响应滞后)

域随机化(Domain Randomization, 每回合重采样, 模拟真实不确定因素):
  质量漂移 m ~ U[0.8,1.2]×m₀            → 载荷变化
  电机效率 kᵢ ~ U[0.75,1.05] (各电机独立) → 电机老化/性能退化(不对称)
  控制延迟 0~60ms (动作缓冲区)             → 通信/执行链路延迟
  IMU/位置观测噪声 (高斯)                  → 传感器噪声
  风扰 w (常值偏差 + OU过程阵风)           → 外部扰动

任务(参考轨迹):
  hover : 悬停于 (0,0,1.0)
  circle: 半径0.8m、周期6s的水平圆(高度1.0m)
  eight : Lissajous(2:1) 8字轨迹(周期10s, 幅度0.8m, 高度1.0m)
"""
from collections import deque
from typing import Callable, Tuple

import numpy as np

G = 9.81
U_HOVER = 0.41          # 标称悬停油门 = M0·G/(4·FMAX) ≈ 0.409


def rpy_to_R(rpy):
    """欧拉角(ZYX: 偏航ψ·俯仰θ·滚转φ)→旋转矩阵 R = Rz(ψ)Ry(θ)Rx(φ)"""
    phi, theta, psi = rpy
    cph, sph = np.cos(phi), np.sin(phi)
    cth, sth = np.cos(theta), np.sin(theta)
    cps, sps = np.cos(psi), np.sin(psi)
    return np.array([
        [cps * cth, cps * sth * sph - sps * cph, cps * sth * cph + sps * sph],
        [sps * cth, sps * sth * sph + cps * cph, sps * sth * cph - cps * sph],
        [-sth, cth * sph, cth * cph]])


def euler_rate_matrix(rpy):
    """机体角速度 ω → 欧拉角速率 (φ̇,θ̇,ψ̇) 的变换矩阵 E(φ,θ)"""
    phi, theta, _ = rpy
    tth = np.tan(np.clip(theta, -1.5, 1.5))
    cph, sph = np.cos(phi), np.sin(phi)
    cth = max(np.cos(theta), 1e-3)
    return np.array([
        [1.0, sph * tth, cph * tth],
        [0.0, cph, -sph],
        [0.0, sph / cth, cph / cth]])


# ----------------------------------------------------------------------
# 参考轨迹(位置、速度、偏航角)
# ----------------------------------------------------------------------
def _make_task(task: str):
    if task == "hover":
        def p_ref(t): return np.array([0.0, 0.0, 1.0])
        def v_ref(t): return np.zeros(3)
        def psi_ref(t): return 0.0
    elif task == "circle":
        R, T = 0.8, 6.0
        w = 2 * np.pi / T

        def p_ref(t):
            return np.array([R * np.cos(w * t), R * np.sin(w * t), 1.0])

        def v_ref(t):
            return np.array([-R * w * np.sin(w * t), R * w * np.cos(w * t), 0.0])

        def psi_ref(t):  # 机头指向切线方向
            return w * t + np.pi / 2
    elif task == "eight":
        A, T = 0.8, 10.0
        w = 2 * np.pi / T

        def p_ref(t):
            return np.array([A * np.sin(2 * w * t), A * np.sin(w * t), 1.0])

        def v_ref(t):
            return np.array([2 * A * w * np.cos(2 * w * t), A * w * np.cos(w * t), 0.0])

        def psi_ref(t):
            # 8 字轨迹在交叉点处速度方向会瞬时反向, 若要求机头始终指向切线,
            # 需要瞬间偏航 180°(物理上不合理), 故采用机头定向保持
            return 0.0
    else:
        raise ValueError(f"未知任务: {task}")
    return p_ref, v_ref, psi_ref


# ----------------------------------------------------------------------
# 仿真环境
# ----------------------------------------------------------------------
class QuadEnv:
    """四旋翼跟踪控制环境（外环制导 + 内环角速率控制，与真实飞控架构一致）

    观测 21 维: [位置误差(3), 速度误差(3), 欧拉角(3), 角速度/5(3),
                 偏航误差(1), 参考偏航角速率(1), 参考速度(3), 上一步动作(4)]
        —— 显式给出 v_ref 与 ψ̇_ref，策略才能前馈补偿参考轨迹的机动(否则只能滞后跟踪)
    动作 4 维 ∈ [-1,1]^4（"杆量"，与人类飞手/飞控遥控指令一一对应）:
        a[0]   → 总推力指令 T = m0·g·(1 + 0.8·a[0])，a=0 即悬停推力
        a[1:3] → 期望滚转/俯仰角 φd,θd = 0.5·a[1:3]  (rad)
        a[3]   → 期望偏航角速率 ψ̇d = 1.5·a[3]       (rad/s)
    分层: 环境内置 200Hz 内环，把"期望姿态"跟踪为"实际姿态"
          (姿态环: ω_ref = K_ATT·(att_des − att) → 角速率环: τ = I₀·K_OM·(ω_ref − ω))。
          外环(50Hz)即待学习/待设计的制导律，其被控对象为"一阶姿态滞后 + 平动积分"。
    —— 真实飞控（PX4/ArduPilot）的外环输出正是"推力 + 姿态/角速率设定值"，架构一致。
    """

    M0 = 1.0                                   # 标称质量 kg
    # 转动惯量: 4 个电机(各约0.15kg)位于 X 型臂端(半径 0.16m / 0.226m)
    #   Ixx = Σ mᵢyᵢ² ≈ 4×0.15×0.16² = 1.3e-2;  Izz ≈ 4×0.15×0.226² = 2.4e-2
    I0 = np.diag([1.3e-2, 1.3e-2, 2.4e-2])
    L = 0.16                                    # 机臂长度 m
    FMAX = 6.0                                  # 单电机最大推力 N(总24N≈2.4倍悬停)
    KT = 0.025                                  # 反扭矩系数
    TAU_M = 0.02                                # 电机时间常数 s
    EP_LEN = 500                                # 回合步数(10s @ 50Hz)
    W_MAX = 6.0                                 # 内环角速率上限 rad/s
    K_OM = 25.0                                 # 内环角速率环增益 1/s
    N_SUB = 4                                   # 内环子步数(200Hz，远快于内环带宽)
    T_SPAN = 0.8                                # 推力指令相对悬停的调节范围
    ATT_MAX = 0.5                               # 期望姿态角上限 rad(约28.6°)
    K_ATT = 6.0                                 # 姿态环增益 1/s(姿态一阶时间常数≈167ms)
    YAW_RATE_MAX = 1.5                          # 期望偏航角速率上限 rad/s

    def __init__(self, task: str = "hover", seed: int = 0,
                 domain_randomization: bool = False, wind_on: bool = False,
                 preset: dict = None):
        self.task = task
        self.rng = np.random.default_rng(seed)
        self.dr = domain_randomization
        self.wind_on = wind_on or domain_randomization
        self.preset = preset or {}                # 固定扰动预设(评估矩阵用)
        self.dt = 0.02                          # 50Hz 控制周期
        self.kv = 0.08                          # 平动气动阻尼

        # X 型布局电机位置(机体系)
        self.arms = np.array([[self.L, self.L, 0.0],
                              [-self.L, self.L, 0.0],
                              [-self.L, -self.L, 0.0],
                              [self.L, -self.L, 0.0]])
        # 混控矩阵: [T, τx, τy, τz]ᵀ = M @ [f1..f4]ᵀ
        L, kt = self.L, self.KT
        self.M = np.array([[1.0, 1.0, 1.0, 1.0],
                           [L, L, -L, -L],
                           [-L, L, L, -L],
                           [kt, -kt, kt, -kt]])
        self.Minv = np.linalg.inv(self.M)
        self.Mtau = self.M[1:4]                 # f → [τx,τy,τz] 的子矩阵(免去 cross+sum)
        self.I0inv = np.linalg.inv(self.I0)

        self.p_ref, self.v_ref, self.psi_ref = _make_task(task)
        self.reset()

    # ---------------- 域随机化参数采样 ----------------
    def _sample_params(self):
        if self.dr:
            mass = self.M0 * self.rng.uniform(0.8, 1.2)
            kmot = self.rng.uniform(0.75, 1.05, size=4)    # 各电机独立退化
            delay = int(self.rng.integers(0, 4))          # 0~3 步(0~60ms)
            gyro_sigma, pos_sigma = 0.02, 0.01
            wind_bias = self.rng.uniform(-1.5, 1.5, 3)
            wind_bias[2] *= 0.3
        else:
            mass, kmot = self.M0, np.ones(4)
            delay = 0
            gyro_sigma, pos_sigma = 0.0, 0.0
            wind_bias = np.zeros(3)
        # 固定扰动预设覆盖(评估矩阵: 单因素确定性扰动)
        if "mass" in self.preset:
            mass = self.preset["mass"]
        if "kmot" in self.preset:
            kmot = np.asarray(self.preset["kmot"], dtype=float)
        if "delay" in self.preset:
            delay = int(self.preset["delay"])
        if "gyro_sigma" in self.preset:
            gyro_sigma = self.preset["gyro_sigma"]
        if "pos_sigma" in self.preset:
            pos_sigma = self.preset["pos_sigma"]
        if "wind" in self.preset:
            wind_bias = np.asarray(self.preset["wind"], dtype=float)
            self.wind_on = True
        return dict(mass=mass, kmot=kmot, delay=delay,
                   gyro_sigma=gyro_sigma, pos_sigma=pos_sigma,
                   wind_bias=wind_bias)

    # ---------------- 16维连续状态 ODE 右端项 ----------------
    def _deriv(self, s, u_eff, prm):
        p, v, rpy, om, f = s[0:3], s[3:6], s[6:9], s[9:12], s[12:16]
        f_cmd = self.FMAX * prm["kmot"] * u_eff
        dfdt = (f_cmd - f) / self.TAU_M                       # 电机一阶滞后
        # 旋翼力矩 = M 的末三行 × f (等价于 Σrᵢ×(fᵢe_z) + 反扭矩项)
        tau_body = self.Mtau @ f
        # 平动: 推力沿机体 z 轴(R 的第三列)
        acc = (rpy_to_R(rpy)[:, 2] * f.sum()) / prm["mass"] \
            - np.array([0.0, 0.0, G]) - self.kv * v + self._wind / prm["mass"]
        # 转动(欧拉方程)
        om_dot = self.I0inv @ (tau_body - np.cross(om, self.I0 @ om))
        rpy_dot = euler_rate_matrix(rpy) @ om
        return np.concatenate([v, acc, rpy_dot, om_dot, dfdt])

    # ---------------- 环境接口 ----------------
    def reset(self) -> np.ndarray:
        self.prm = self._sample_params()
        self._wind = self.prm["wind_bias"].copy()
        self._t = 0.0
        # 初始状态对齐参考轨迹: 否则 circle 开场即有 0.8m 位置阶跃 + 0.8m/s 速度阶跃,
        # 策略输出立刻饱和 → 7 步内翻覆(实测), 学习信号完全失效
        pr0, vr0 = self.p_ref(0.0), self.v_ref(0.0)
        p0 = pr0 + self.rng.uniform(-0.05, 0.05, 3)
        v0 = vr0 + self.rng.uniform(-0.02, 0.02, 3)
        rpy0 = np.array([self.rng.uniform(-0.02, 0.02),
                         self.rng.uniform(-0.02, 0.02),
                         self.psi_ref(0.0) + self.rng.uniform(-0.02, 0.02)])
        f0 = np.full(4, self.prm["mass"] * G / 4.0)          # 电机初始化为悬停平衡
        self.s = np.concatenate([p0, v0, rpy0, np.zeros(3), f0])
        self.abuf = deque([np.zeros(4) for _ in range(8)], maxlen=8)
        self.prev_u = np.zeros(4)
        self.hist = [self.s.copy()]
        return self._obs()

    def _obs(self) -> np.ndarray:
        p, v, rpy, om = self.s[0:3], self.s[3:6], self.s[6:9], self.s[9:12]
        pr, vr = self.p_ref(self._t), self.v_ref(self._t)
        e_pos = pr - p
        e_vel = vr - v
        yaw_err = (self.psi_ref(self._t) - rpy[2] + np.pi) % (2 * np.pi) - np.pi
        # 参考偏航角速率(数值差分): 给出它, 才能前馈补偿圆周飞行所需的持续偏航
        hs = 1e-3
        yawrate_ref = float((self.psi_ref(self._t + hs)
                             - self.psi_ref(self._t - hs)) / (2 * hs))
        # 观测噪声(IMU/定位)
        om_n = om + self.rng.normal(0, self.prm["gyro_sigma"], 3) \
            if self.prm["gyro_sigma"] > 0 else om
        if self.prm["pos_sigma"] > 0:
            e_pos = e_pos + self.rng.normal(0, self.prm["pos_sigma"], 3)
            e_vel = e_vel - self.rng.normal(0, 2 * self.prm["pos_sigma"], 3)
        return np.concatenate([e_pos, e_vel, rpy, om_n / 5.0,
                              [yaw_err, yawrate_ref], vr, self.prev_u]).astype(np.float32)

    def step(self, u: np.ndarray) -> Tuple[np.ndarray, float, bool, dict]:
        u = np.clip(np.asarray(u, dtype=np.float64).reshape(4), -1.0, 1.0)
        u_prev = self.prev_u.copy()          # 动作时间平滑惩罚用(须在覆盖前保存)
        self.abuf.append(u.copy())
        delay = self.prm["delay"]
        u_eff = self.abuf[-1 - delay] if delay > 0 else u
        # 风扰: 仅在开启扰动时演化 OU 过程阵风; 标称工况必须无风(否则零动作都悬停不住 —— 实测)
        if self.wind_on:
            self._wind = self._wind * (1 - self.dt / 0.8) \
                + self.rng.normal(0, 0.35 * np.sqrt(self.dt), 3)
            self._wind = np.clip(self._wind + self.prm["wind_bias"], -3.0, 3.0)

        # ---- 外环杆量指令 → 姿态环(期望姿态→角速率) → 角速率环 → 电机推力 ----
        T_cmd = self.M0 * G * (1.0 + self.T_SPAN * u_eff[0])     # 总推力指令 N
        att_des = self.ATT_MAX * u_eff[1:3]                      # 期望滚转/俯仰 rad
        yawrate_des = self.YAW_RATE_MAX * u_eff[3]               # 期望偏航角速率
        h = self.dt / self.N_SUB
        for _ in range(self.N_SUB):
            # 姿态环: 期望姿态 → 期望机体角速率(比例控制)
            w_ref = np.array([self.K_ATT * (att_des[0] - self.s[6]),
                              self.K_ATT * (att_des[1] - self.s[7]),
                              yawrate_des])
            w_ref = np.clip(w_ref, -self.W_MAX, self.W_MAX)
            # 角速率环: 只用名义惯量；再经混控矩阵分配到 4 个电机
            tau = self.I0 @ (self.K_OM * (w_ref - self.s[9:12]))
            f_des = self.Minv @ np.array([T_cmd, tau[0], tau[1], tau[2]])
            u_mot = np.clip(f_des / self.FMAX, 0.0, 1.0)          # 名义 kmot=1
            k1 = self._deriv(self.s, u_mot, self.prm)
            k2 = self._deriv(self.s + 0.5 * h * k1, u_mot, self.prm)
            k3 = self._deriv(self.s + 0.5 * h * k2, u_mot, self.prm)
            k4 = self._deriv(self.s + h * k3, u_mot, self.prm)
            self.s = self.s + (h / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
        self._t += self.dt
        self.prev_u = u.copy()
        self.hist.append(self.s.copy())

        # 奖励: 跟踪误差二次型 + 姿态/偏航协调/角速度正则 + 动作时间平滑 + 存活项
        p, v, rpy, om = self.s[0:3], self.s[3:6], self.s[6:9], self.s[9:12]
        pr, vr = self.p_ref(self._t), self.v_ref(self._t)
        e, ve = p - pr, v - vr
        yaw_err = (self.psi_ref(self._t) - rpy[2] + np.pi) % (2 * np.pi) - np.pi
        # 动作时间平滑: 惩罚逐拍翻转(抑制高频切换的退化解)
        du_rate = float(((u - u_prev) ** 2).sum())
        r = (-1.0 * float(e @ e)
             - 0.10 * float(ve @ ve)
             - 0.05 * (rpy[0] ** 2 + rpy[1] ** 2)   # 姿态正则须轻: 倾斜是产生侧向加速度的必要手段
             - 0.03 * float(yaw_err ** 2)
             - 0.02 * float(om @ om)
             - 0.05 * du_rate
             + 0.10)

        terminated = bool(p[2] < 0.05 or np.linalg.norm(p) > 3.5
                          or abs(rpy[0]) > 1.0 or abs(rpy[1]) > 1.0)
        if terminated:
            r -= 5.0
        truncated = self._t >= self.EP_LEN * self.dt
        info = {"t": self._t, "pos": p.copy(), "terminated": terminated}
        return self._obs(), float(r), terminated or truncated, info

    # ---------------- 评估 ----------------
    def evaluate(self, policy, episodes: int = 10) -> dict:
        """确定性评估: 位置 RMSE / 坠机率 / 轨迹(用于画图)"""
        errs, terms, tracks = [], 0, []
        for _ in range(episodes):
            o = self.reset()
            ep_err, traj = [], [self.s[0:3].copy()]
            for _ in range(self.EP_LEN):
                u = policy(o)
                o, _, done, info = self.step(u)
                ep_err.append(np.linalg.norm(info["pos"] - self.p_ref(self._t)))
                traj.append(info["pos"].copy())
                if done:
                    terms += int(info["terminated"])
                    break
            errs.append(float(np.mean(ep_err)))
            tracks.append(np.array(traj))
        return {"pos_rmse": float(np.sqrt(np.mean(np.square(errs)))),
                "mean_err": float(np.mean(errs)),
                "term_rate": terms / episodes,
                "trajectories": tracks}


if __name__ == "__main__":
    # 冒烟测试: 随机策略应迅速失控(验证开环不稳定性)
    env = QuadEnv(task="hover", seed=0)
    rng = np.random.default_rng(0)
    o = env.reset()
    print(f"观测维度: {o.shape}, 动作维度: 4")
    total_r, steps = 0.0, 0
    for _ in range(env.EP_LEN):
        o, r, done, info = env.step(rng.uniform(0, 1, 4))
        total_r += r
        steps += 1
        if done:
            print(f"  第{steps}步终止: pos={np.round(info['pos'], 2)}, "
                  f"坠机={info['terminated']}")
            break
    print(f"随机策略: 累计奖励 {total_r:.1f}, 存活 {steps}/{env.EP_LEN} 步")
