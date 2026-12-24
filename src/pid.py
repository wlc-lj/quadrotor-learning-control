# -*- coding: utf-8 -*-
"""
pid.py —— 串级制导律基线(经典控制方法对照)

与 RL 策略共用同一被控接口(总推力 + 机体角速率指令)，保证对比公平:
  外环(位置 PD)  e_p, e_v → 期望加速度 a_des = Kp·e_p + Kd·e_v + a_ref(前馈)
                期望合力矢量 T_v = m₀(a_des + g·e_z)，推力指令 T = |T_v|
  姿态解算       R_des 由 T_v 方向与期望偏航 ψd 构造(Mellinger-Kumar 2011 双矢量法)
  姿态→角速率    由姿态误差构造期望机体系角速率 ω_ref = k_att · e_R
                 —— 这正是真实飞控的"外环输出角速率设定值"的做法(杆量→角速率)
  内环             由环境内置(400Hz 角速率环)，PID 与 RL 共用

注意: 控制器仅使用标称参数 m₀、f_max，不知道真实质量/电机效率(与 RL 信息条件一致)。
"""
import numpy as np

from quadenv import G


class CascadedPID:
    def __init__(self, env, gains=None):
        self.env = env
        g = gains or {}
        self.kp_p = g.get("kp_p", 4.0)       # 位置环 Kp (1/s²)
        self.kd_p = g.get("kd_p", 3.6)       # 位置环 Kd (1/s)
        self.kp_yaw = g.get("kp_yaw", 2.0)   # 偏航角→偏航角速率
        self.k_yawrate = g.get("k_yawrate", 1.5)
        self.amax = g.get("amax", 5.0)
        self.m0 = 1.0

    def control(self, o: np.ndarray, t: float) -> np.ndarray:
        e_pos, e_vel = o[0:3], o[3:6]          # 观测中的位置/速度误差(可含噪声)
        rpy, om = o[6:9], o[9:12] * 5.0         # 欧拉角 / 角速度
        yaw_err = o[12]
        yawrate_ref = o[13] if len(o) > 13 else 0.0
        env = self.env

        # ---- 外环: 位置 PD + 参考加速度前馈 ----
        h = 1e-3
        a_ref = (env.v_ref(t + h) - env.v_ref(t - h)) / (2 * h)
        a_des = self.kp_p * e_pos + self.kd_p * e_vel + a_ref
        na = np.linalg.norm(a_des)
        if na > self.amax:
            a_des = a_des / na * self.amax
        Tv = self.m0 * (a_des + np.array([0.0, 0.0, G]))   # 期望合力矢量(世界系)
        T = float(np.linalg.norm(Tv))
        if T < 1e-6:
            return np.zeros(4)

        # ---- 姿态解算: 双矢量法构造 R_des ----
        b3 = Tv / T
        psi_d = rpy[2] + np.clip(self.kp_yaw * yaw_err, -0.5, 0.5)
        b1 = np.array([np.cos(psi_d), np.sin(psi_d), 0.0])
        b2 = np.cross(b3, b1)
        nb2 = np.linalg.norm(b2)
        if nb2 < 1e-6:
            b2 = np.array([0.0, 1.0, 0.0])
        else:
            b2 = b2 / nb2
        b1 = np.cross(b2, b3)
        R_des = np.column_stack([b1, b2, b3])
        theta_d = np.arcsin(np.clip(-R_des[2, 0], -1, 1))
        phi_d = np.arctan2(R_des[2, 1], R_des[2, 2])
        yaw_e = (psi_d - rpy[2] + np.pi) % (2 * np.pi) - np.pi

        # ---- 动作编码("杆量"): [推力指令, 期望滚转, 期望俯仰, 期望偏航角速率] ----
        u0 = (T / (self.m0 * G) - 1.0) / env.T_SPAN
        u1 = phi_d / env.ATT_MAX
        u2 = theta_d / env.ATT_MAX
        u3 = np.clip(self.k_yawrate * yaw_e + yawrate_ref / env.YAW_RATE_MAX, -1.0, 1.0)
        return np.clip(np.array([u0, u1, u2, u3]), -1.0, 1.0)


def make_pid_policy(env, gains=None):
    """返回 env.evaluate 兼容的策略闭包 policy(o)"""
    pid = CascadedPID(env, gains)
    return lambda o: pid.control(o, env._t)
