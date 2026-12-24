# -*- coding: utf-8 -*-
"""
ppt_gen.py —— 生成汇报 PPT(16:9, 22 页)

叙事主线:
  背景 → 项目定位(差异化) → MDP 建模 → 数据特点(4 页) → 三条方法路线 →
  工程实现难点 → 实验协议 → 结果(4 页) → 讨论 → 结论

数据全部来自 results/metrics/*.csv, 图来自 results/figures/*.png
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import pandas as pd
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
MET = ROOT / "results" / "metrics"
FIG = ROOT / "results" / "figures"
AST = ROOT / "assets"
LOGO_W = AST / "nuist_logo_white.png"      # 白色校名组合标（用于深色底）
BADGE = AST / "automation_badge.png"       # 自动化学院院徽
OUT = ROOT / "无人机轨迹跟踪的模仿学习控制_机器学习项目.pptx"
OUT_SHORT = ROOT / "无人机轨迹跟踪_5分钟汇报.pptx"

PRIMARY = RGBColor(0x1F, 0x3B, 0x66)
ACCENT = RGBColor(0xC0, 0x00, 0x00)
DARK = RGBColor(0x2B, 0x2B, 0x2B)
GRAY = RGBColor(0x5A, 0x5A, 0x5A)
LIGHT = RGBColor(0xED, 0xF1, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2E, 0x8B, 0x57)
ORANGE = RGBColor(0xE0, 0x8A, 0x1E)
FONT = "微软雅黑"
SW, SH = Inches(13.333), Inches(7.5)


def _ea(run):
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", FONT)


def txt(slide, x, y, w, h, text, size=16, bold=False, color=DARK,
        align=PP_ALIGN.LEFT, spacing=1.15):
    tb = slide.shapes.add_textbox(int(x), int(y), int(w), int(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
        _ea(r)
    return tb


def txtmid(slide, x, y, w, h, text, size=16, bold=False, color=DARK,
           align=PP_ALIGN.LEFT, spacing=1.15):
    from pptx.enum.text import MSO_ANCHOR
    tb = txt(slide, x, y, w, h, text, size=size, bold=bold, color=color,
             align=align, spacing=spacing)
    tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tb


def title_bar(slide, title, subtitle=""):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, Inches(0.92))
    bar.fill.solid(); bar.fill.fore_color.rgb = PRIMARY
    bar.line.fill.background(); bar.shadow.inherit = False
    txt(slide, Inches(0.5), Inches(0.12), Inches(10.6), Inches(0.55),
        title, size=24, bold=True, color=WHITE)
    if subtitle:
        txt(slide, Inches(0.5), Inches(0.62), Inches(10.6), Inches(0.3),
            subtitle, size=11, color=RGBColor(0xC3, 0xD1, 0xE8))
    # 右上角校徽（白色版，深色底上可见）
    if LOGO_W.exists():
        slide.shapes.add_picture(str(LOGO_W), Inches(11.42), Inches(0.24),
                                 height=Inches(0.44))


def cover_logo(slide, badge=True):
    """封面顶部居中的校徽组合 + 可选院徽"""
    if LOGO_W.exists():
        w = Inches(3.5)
        slide.shapes.add_picture(str(LOGO_W), int((SW - w) / 2),
                                 Inches(0.52), width=w)
    if badge and BADGE.exists():
        d = Inches(0.78)
        slide.shapes.add_picture(str(BADGE), int((SW - d) / 2),
                                 Inches(6.35), width=d)


def footer(slide, idx):
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(7.03),
                                Inches(12.33), Emu(9525))
    ln.fill.solid(); ln.fill.fore_color.rgb = LIGHT
    ln.line.fill.background(); ln.shadow.inherit = False
    txt(slide, Inches(12.3), Inches(7.08), Inches(0.8), Inches(0.3),
        str(idx), size=10, color=GRAY, align=PP_ALIGN.RIGHT)


def pic(slide, path, x, y, max_w, max_h):
    path = Path(path)
    if not path.exists():
        box(slide, x, y + max_h / 2 - Inches(0.3), max_w, Inches(0.6),
            f"[图缺失: {path.name}]", LIGHT, text_color=GRAY, size=11)
        return None
    im = Image.open(path)
    ratio = im.width / im.height
    if max_w / max_h > ratio:
        h = max_h; w = h * ratio
    else:
        w = max_w; h = w / ratio
    return slide.shapes.add_picture(str(path), int(x + (max_w - w) / 2), int(y),
                                    width=int(w), height=int(h))


def bullets(slide, x, y, w, items, size=14, marker="▪", gap=7):
    n = len(items)
    tb = slide.shapes.add_textbox(int(x), int(y), int(w), Inches(0.55 * n))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.26
        p.space_after = Pt(gap)
        r1 = p.add_run(); r1.text = f"{marker} "
        r1.font.size = Pt(size); r1.font.bold = True
        r1.font.color.rgb = ACCENT; r1.font.name = FONT; _ea(r1)
        r2 = p.add_run(); r2.text = head
        r2.font.size = Pt(size); r2.font.bold = True
        r2.font.color.rgb = PRIMARY; r2.font.name = FONT; _ea(r2)
        if body:
            r3 = p.add_run(); r3.text = "：" + body
            r3.font.size = Pt(size); r3.font.color.rgb = DARK
            r3.font.name = FONT; _ea(r3)
    return tb


def add_table(slide, x, y, w, rows, widths=None, size=11, head=11.5,
              hl_rows=(), row_h=0.31):
    n, m = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n, m, int(x), int(y), int(w),
                                   Inches(row_h * n))
    tbl = shape.table
    if widths:
        for j, wd in enumerate(widths):
            tbl.columns[j].width = int(wd)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_top = c.margin_bottom = Emu(10000)
            c.vertical_anchor = 1
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(val)
            r.font.name = FONT; _ea(r)
            is_head = i == 0
            r.font.size = Pt(head if is_head else size)
            r.font.bold = is_head or (i in hl_rows)
            if is_head:
                c.fill.solid(); c.fill.fore_color.rgb = PRIMARY
                r.font.color.rgb = WHITE
            elif i in hl_rows:
                c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xFB, 0xE5, 0xE5)
                r.font.color.rgb = ACCENT
            else:
                c.fill.solid()
                c.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
                r.font.color.rgb = DARK
    return tbl


def box(slide, x, y, w, h, text, fill, text_color=WHITE, size=13, bold=True,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None):
    sp = slide.shapes.add_shape(shape, int(x), int(y), int(w), int(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(1.2)
    sp.shadow.inherit = False
    tf = sp.text_frame
    tf.word_wrap = True
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 1.2
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = text_color; r.font.name = FONT; _ea(r)
    return sp


def formula(slide, x, y, w, h, text, size=13, color=PRIMARY):
    sp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, int(x), int(y),
                                int(w), int(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = LIGHT
    sp.line.color.rgb = RGBColor(0xC5, 0xD3, 0xE8); sp.line.width = Pt(1)
    sp.shadow.inherit = False
    tf = sp.text_frame
    tf.word_wrap = True
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = 1.35
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.color.rgb = color
        r.font.name = "Cambria Math"; _ea(r)
    return sp


def new(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def get(df, task, algo, col="pos_rmse"):
    if df is None:
        return None
    r = df[(df.task == task) & (df.algo == algo)]
    return float(r[col].iloc[0]) if len(r) else None


# ======================================================================
def build_full(prs):
    pg = 0

    mp = MET / "main_results.csv"
    rp = MET / "robust_results.csv"
    main_df = pd.read_csv(mp) if mp.exists() else None
    rob_df = pd.read_csv(rp) if rp.exists() else None

    # ------------------------------------------------ 1 封面
    s = new(prs); pg += 1
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.fill.solid(); bg.fill.fore_color.rgb = PRIMARY
    bg.line.fill.background(); bg.shadow.inherit = False
    cover_logo(s, badge=True)
    bd = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.42), SW, Inches(0.055))
    bd.fill.solid(); bd.fill.fore_color.rgb = ACCENT
    bd.line.fill.background(); bd.shadow.inherit = False
    txt(s, Inches(0.85), Inches(2.72), Inches(11.6), Inches(1.5),
        "四旋翼无人机轨迹跟踪的\n模仿学习与控制方法对比研究",
        size=32, bold=True, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.35)
    txt(s, Inches(0.85), Inches(4.62), Inches(11.6), Inches(0.9),
        "自研六自由度仿真 · 行为克隆 + DAgger · PPO 对照 · 域随机化鲁棒性评估",
        size=14, color=RGBColor(0xC3, 0xD1, 0xE8), align=PP_ALIGN.CENTER)
    txt(s, Inches(0.85), Inches(5.55), Inches(11.6), Inches(1.4),
        "机器学习课程项目汇报\n汇报人：王良臣　|　控制工程　|　2026 年 12 月",
        size=15, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.6)

    # ------------------------------------------------ 2 大纲
    s = new(prs); pg += 1
    title_bar(s, "汇报大纲", "Outline")
    items = [
        ("01", "研究背景与项目定位", "无人机控制难点；本项目与常见案例的差异在哪"),
        ("02", "问题建模：马尔可夫决策过程", "21 维观测 / 4 维动作 / 奖励 / 终止条件"),
        ("03", "数据特点", "仿真动力学、三类任务、观测分布、域随机化参数空间"),
        ("04", "模型方法", "串级 PID 教师 / 行为克隆 + DAgger / PPO，三条路线逐条介绍"),
        ("05", "实验结果", "精度主对比、轨迹可视化、鲁棒性矩阵、PPO 失败分析"),
        ("06", "讨论与结论", "为什么学习型策略没能超过 PID；局限与后续工作"),
    ]
    y = Inches(1.32)
    for num, head, body in items:
        box(s, Inches(0.8), y, Inches(0.62), Inches(0.62), num, PRIMARY, size=15)
        txt(s, Inches(1.66), y + Inches(0.02), Inches(10.6), Inches(0.34),
            head, size=15.5, bold=True, color=PRIMARY)
        txt(s, Inches(1.66), y + Inches(0.37), Inches(10.6), Inches(0.3),
            body, size=12, color=GRAY)
        y += Inches(0.93)

    # ------------------------------------------------ 3 研究背景
    s = new(prs); pg += 1
    title_bar(s, "研究背景：为什么用机器学习做无人机控制", "Background")
    bullets(s, Inches(0.55), Inches(1.15), Inches(7.55), [
        ("欠驱动耦合", "4 个推力输入要控制 6 个自由度，位置必须靠“先倾斜、再产生水平分力”间接实现"),
        ("强非线性快动态", "推力与电机转速近似二次关系；姿态回路时间常数在 20ms 量级，对控制周期极敏感"),
        ("参数不确定", "质量随载荷变化、四轴电机效率不一致且随老化衰减、执行链路存在数十毫秒延迟"),
        ("扰动难建模", "气动阻力、地面效应、阵风，都是难以写成精确解析式的项"),
        ("经典控制的结构性局限", "PID 增益按标称模型整定；一旦质量或电机状态漂移，前馈项就失配，性能断崖式退化"),
    ], size=13)
    box(s, Inches(8.35), Inches(1.15), Inches(4.45), Inches(1.75),
        "核心研究问题\n\n学习型控制器能否在轨迹跟踪任务上\n达到甚至超过手工调参的 PID，\n并且在参数漂移下更鲁棒？",
        PRIMARY, size=13, bold=False)
    box(s, Inches(8.35), Inches(3.15), Inches(4.45), Inches(2.55),
        "本文给出的回答\n\n① 标称条件下：能追平（悬停 4.8mm）\n"
        "② 动态任务上：略差（3 倍以内）\n"
        "③ 鲁棒性上：不能超越教师\n"
        "④ 端到端 RL：本设定下未收敛",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=12.5, bold=False)
    txt(s, Inches(0.55), Inches(6.35), Inches(7.55), Inches(0.5),
        "注：本文不回避负结果——“模仿学习继承但不超越教师”本身就是有信息量的结论。",
        size=12, color=GRAY)
    footer(s, pg)

    # ------------------------------------------------ 4 项目定位
    s = new(prs); pg += 1
    title_bar(s, "项目定位：与常见课程案例的差异", "What Makes This Project Different")
    rows = [["维度", "常见做法（典型案例）", "本项目做法"],
            ["数据来源", "直接调用 Gym / MuJoCo 现成环境\n或下载现成数据集",
             "完全自研六自由度仿真器\n物理参数、内环、噪声全部自己写"],
            ["控制接口", "直接把电机油门/力矩交给策略\n（真实飞控中不可行）",
             "学“杆量”接口（与 PX4 遥控指令对应）\n内环 200Hz 保持不变"],
            ["算法", "调用 stable-baselines3 / RLlib\n一行 import 完事",
             "PPO、SAC、行为克隆、DAgger\n全部从零用 PyTorch 实现"],
            ["评价", "只报一条学习曲线\n单一工况",
             "3 任务 × 3 算法 × 8 种扰动\n共 96 组量化评估"],
            ["结论取向", "展示“我的方法更好”",
             "如实报告 PPO 未收敛\n并给出机理层面的原因分析"]]
    add_table(s, Inches(0.55), Inches(1.15), Inches(12.25), rows,
              widths=[Inches(1.55), Inches(5.1), Inches(5.6)],
              size=10.5, head=11.5, row_h=0.72)
    bullets(s, Inches(0.55), Inches(5.15), Inches(12.25), [
        ("代码规模", "约 2000 行 Python，环境 / 算法 / 训练 / 评估 / 绘图全链路可复现"),
        ("可迁移性", "换任务只需改参考轨迹函数；换机体只需改物理参数，算法层不用动"),
    ], size=12.5)
    footer(s, pg)

    # ------------------------------------------------ 5 MDP 建模
    s = new(prs); pg += 1
    title_bar(s, "问题建模：马尔可夫决策过程", "Problem Formulation")
    formula(s, Inches(0.55), Inches(1.08), Inches(12.25), Inches(0.5),
            "MDP = < S, A, P, r, γ >　；　目标：求 π*(a|s) 最大化  J(π) = E[ Σ γ^t · r(s_t, a_t) ]",
            size=13.5)
    rows = [["要素", "定义", "维度 / 范围"],
            ["观测 s", "位置误差 3 + 速度误差 3 + 欧拉角 3 + 机体角速度/5 3\n"
                      "+ 偏航误差 1 + 参考偏航角速率 1 + 参考速度 3 + 上一步动作 4",
             "21 维连续"],
            ["动作 a", "杆量语义：总推力系数、期望滚转角、期望俯仰角、期望偏航角速率",
             "[-1, 1] 四维"],
            ["奖励 r", "−|e_p|² − 0.1|e_v|² − 0.05(φ²+θ²) − 0.03·e_ψ² − 0.02|ω|²\n"
                      "− 0.05|Δu|² + 0.1；坠机额外 −5",
             "标量（最大化）"],
            ["终止", "高度 < 0.05m / 位置越出 3.5m / |φ| 或 |θ| > 1.0 rad", "坠机判定"],
            ["回合", "500 步 @ 50Hz = 10 秒", "—"]]
    add_table(s, Inches(0.55), Inches(1.78), Inches(12.25), rows,
              widths=[Inches(1.2), Inches(8.4), Inches(2.65)],
              size=10.5, head=11.5, row_h=0.62)
    bullets(s, Inches(0.55), Inches(5.3), Inches(12.25), [
        ("为什么观测里要有 v_ref 和 yawrate_ref", "让策略能做“前馈”——提前知道轨迹要往哪走、机头要转多快，而不是纯靠误差反馈追"),
        ("为什么要有 |Δu|² 惩罚", "不加这一项时策略会学出“隔步反相”的高频抖振，平均力矩≈0 却持续激励姿态形成极限环"),
        ("为什么动作是杆量而不是油门", "真实飞控的 200Hz 内环不会交给神经网络；学外环制导律才具备工程可行性"),
    ], size=12)
    footer(s, pg)

    # ------------------------------------------------ 6 数据特点①
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ①：自研仿真环境与分层控制架构", "Data Characteristics — Simulator")
    pic(s, FIG / "fig1_architecture.png", Inches(0.3), Inches(1.05), Inches(7.5), Inches(4.05))
    bullets(s, Inches(7.95), Inches(1.12), Inches(4.9), [
        ("刚体动力学", "ṗ=v；v̇=R(φ,θ,ψ)·[0,0,Σf]/m − g·e_z − k_v·v；I·ω̇=τ−ω×(Iω)"),
        ("电机一阶滞后", "ḟ=(f_cmd−f)/τ_m，τ_m=20ms，刻画真实电机响应速度"),
        ("RK4 积分", "dt=20ms，四阶龙格-库塔，保证长回合数值稳定"),
        ("数据生成方式", "无外部数据集：每回合由物理引擎自采样 501 个 (s,a,r,s') 四元组"),
        ("物理参数", "m=1.0kg，I=diag(1.3e-2, 1.3e-2, 2.4e-2) kg·m²，臂长 0.16m，单电机最大推力 6N"),
    ], size=11, gap=5)
    box(s, Inches(0.5), Inches(4.95), Inches(12.33), Inches(0.55),
        "分层设计的意义：内环 200Hz 由 PID 与学习型策略共用，两者只在“外环制导律”上不同，"
        "因此性能差异可以干净地归因于制导律本身", LIGHT, text_color=PRIMARY, size=11.5)
    box(s, Inches(0.5), Inches(5.68), Inches(12.33), Inches(0.55),
        "开环不稳定实证：随机策略平均仅存活 11 步（0.22 秒）即姿态失控坠机 → 控制律必须被“学”出来或“设计”出来",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11.5)
    box(s, Inches(0.5), Inches(6.41), Inches(12.33), Inches(0.55),
        "为什么坚持自研而不调库：PyBullet 在 Windows 无预编译 wheel（需 VS 工具链），gym-pybullet-drones 镜像源无匹配发行版 —— 自研反而更快、更可控",
        LIGHT, text_color=GRAY, size=11)
    footer(s, pg)

    # ------------------------------------------------ 7 数据特点②
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ②：三类跟踪任务的轨迹分布", "Tasks & Reference Trajectories")
    pic(s, FIG / "fig2_tasks.png", Inches(0.3), Inches(1.05), Inches(7.9), Inches(4.3))
    bullets(s, Inches(8.3), Inches(1.25), Inches(4.6), [
        ("hover 悬停", "定点保持 (0,0,1)。考核稳态精度，几乎不需要前馈。难度：低"),
        ("circle 圆形", "R=0.8m、T=6s，机头始终指切线，需持续 1.05 rad/s 偏航。难度：中"),
        ("eight 8字", "Lissajous 2:1、T=10s，曲率在交叉点反转。难度：高"),
        ("统一协议", "每格 10 回合 × 501 步，报位置 RMSE 与坠机率"),
        ("设计取舍", "8 字任务改为“机头定向保持”而非指切线——后者在交叉点要求偏航 180° 瞬时反向，物理上不可实现"),
    ], size=11.5, gap=6)
    box(s, Inches(0.5), Inches(5.55), Inches(12.33), Inches(0.75),
        "三类任务的参考轨迹是同一套动力学在不同激励水平下的响应：悬停=零激励，圆形=恒定曲率，8字=时变曲率。"
        "所以能形成“由易到难”的清晰梯度，便于定位方法失效的临界点。",
        LIGHT, text_color=PRIMARY, size=11.5)
    footer(s, pg)

    # ------------------------------------------------ 8 数据特点③
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ③：观测量的分布特征", "Data Characteristics — Observation Statistics")
    pic(s, FIG / "fig3_data_dist.png", Inches(0.35), Inches(1.05), Inches(7.9), Inches(2.55))
    bullets(s, Inches(0.4), Inches(3.85), Inches(12.4), [
        ("量级差异极大", "位置误差在厘米级（1e-2）、角速度在弧度每秒级（1e0），若不标准化，网络的第一层梯度会被大量纲分量主导"),
        ("分布明显多峰", "位置误差直方图出现两个峰：6.5cm 附近是稳态跟随时的主模态，8~10cm 的宽尾对应圆形轨迹的加速/减速段"),
        ("解法：在线标准化", "对每个观测分量维护 Welford 滑动均值方差，归一化后再送入网络；统计量随训练同步更新"),
        ("这一点直接决定成败", "早期版本把“更新后”的统计量用于重算旧策略 log 概率，导致重要性采样比从第一步就不为 1，PPO 的裁剪目标完全失效"),
    ], size=11.5, gap=6)
    footer(s, pg)

    # ------------------------------------------------ 9 数据特点④
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ④：域随机化参数空间", "Domain Randomization — Sim-to-Real 的核心手段")
    pic(s, FIG / "fig8_dr_dist.png", Inches(0.35), Inches(1.05), Inches(7.6), Inches(2.2))
    rows = [["扰动因素", "物理含义", "训练分布", "评估固定值"],
            ["质量 m", "载荷变化", "U[0.8, 1.2] kg", "0.8 / 1.2 kg"],
            ["电机效率 k", "老化/性能退化（四轴独立）", "U[0.75, 1.05]", "全轴 0.85；0.85/1.0 交替"],
            ["控制延迟", "通信与执行链路", "0 ~ 60 ms", "60 ms"],
            ["观测噪声", "IMU 陀螺 / 定位误差", "σ=0.02 / 0.01", "σ=0.05"],
            ["风扰", "常值偏差 + OU 阵风", "±1.5 N，相关 0.8s", "1.2 / 0.6 / 0.3 N"]]
    add_table(s, Inches(8.15), Inches(1.05), Inches(4.75), rows,
              widths=[Inches(1.0), Inches(1.5), Inches(1.25), Inches(1.0)],
              size=8.5, head=9, row_h=0.5)
    bullets(s, Inches(0.4), Inches(3.55), Inches(12.4), [
        ("训练 vs 评估严格分离", "训练时参数随机化以覆盖空间；评估时用确定性固定值，保证结果可复现、可比、不“偷看”"),
        ("一个隐蔽的 bug", "风扰的 OU 过程最初没受 wind_on 开关控制，标称工况下每步仍在注入约 0.2N 的随机游走风。"
                       "修复后 PID 悬停误差从 0.061m 降到 0.0053m，改善了整整 10 倍"),
        ("代价与收益", "随机化让训练曲线更低更抖（等价于更难的任务），换来的是部署到真实机体（参数必然不同）时不出现性能断崖"),
    ], size=11.5, gap=6)
    footer(s, pg)

    # ------------------------------------------------ 10 方法总览
    s = new(prs); pg += 1
    title_bar(s, "模型方法总览：三条技术路线", "Three Approaches")
    y = Inches(1.25)
    xs = [Inches(0.55), Inches(4.75), Inches(8.95)]
    box(s, xs[0], y, Inches(3.9), Inches(0.75), "① 串级 PID（基线 / 教师）",
        LIGHT, text_color=PRIMARY, line=PRIMARY, size=13)
    box(s, xs[1], y, Inches(3.9), Inches(0.75), "② 行为克隆 + DAgger（主线）",
        PRIMARY, size=13)
    box(s, xs[2], y, Inches(3.83), Inches(0.75), "③ PPO 强化学习（对照）",
        ORANGE, size=13)

    for x, (k, v) in zip(xs, [
        ("类型", "经典控制，无学习"),
        ("类型", "监督学习（模仿学习）"),
        ("类型", "深度强化学习，无监督信号"),
    ]):
        txt(s, x, Inches(2.12), Inches(3.9), Inches(0.3), f"{k}：{v}",
            size=11, color=GRAY)

    rows = [["", "① 串级 PID", "② 行为克隆 BC", "③ PPO"],
            ["训练信号", "不需要（人工整定增益）", "PID 教师给出的示范动作", "奖励函数（稀疏的任务信号）"],
            ["所需数据", "0", "约 3 万条 (s, a) 对", "数十万步在线交互"],
            ["优化目标", "—", "min |π(s) − a_teacher|²", "max E[Σγ^t r]"],
            ["优势", "标称精度极高、可解释", "一次监督训练即可，稳定复现", "原则上可超越教师"],
            ["风险", "参数漂移即失效", "协变量偏移；上限=教师", "探索噪声大时直接坠机"]]
    add_table(s, Inches(0.55), Inches(2.55), Inches(12.25), rows,
              widths=[Inches(1.35), Inches(3.5), Inches(3.5), Inches(3.9)],
              size=10.5, head=11.5, row_h=0.55)
    box(s, Inches(0.55), Inches(6.15), Inches(12.25), Inches(0.6),
        "本文的实际推进路径：先用 PID 建立可信基线 → 用 PID 当教师做模仿学习（主线）→ 再试端到端 PPO（对照）→ 最后横向比鲁棒性",
        LIGHT, text_color=PRIMARY, size=11.5)
    footer(s, pg)

    # ------------------------------------------------ 11 方法① PID
    s = new(prs); pg += 1
    title_bar(s, "方法 ①：串级 PID 基线（同时充当教师）", "Cascaded PD with Acceleration Feedforward")
    y = Inches(1.15)
    box(s, Inches(0.55), y, Inches(2.3), Inches(0.85), "位置环 PD\n+ 加速度前馈",
        LIGHT, text_color=PRIMARY, line=PRIMARY, size=11.5)
    box(s, Inches(3.05), y, Inches(2.3), Inches(0.85), "期望姿态解算\n双矢量法",
        RGBColor(0x2E, 0x75, 0xB6), size=11.5)
    box(s, Inches(5.55), y, Inches(2.3), Inches(0.85), "姿态环 P\n滚转/俯仰/偏航",
        PRIMARY, size=11.5)
    box(s, Inches(8.05), y, Inches(2.15), Inches(0.85), "杆量输出\n4 维",
        RGBColor(0x54, 0x71, 0x8D), size=11.5)
    box(s, Inches(10.4), y, Inches(2.4), Inches(0.85), "环境内环\n200Hz 姿态跟踪",
        RGBColor(0x8A, 0xA6, 0xBF), size=11.5)

    formula(s, Inches(0.55), Inches(2.25), Inches(12.25), Inches(0.85),
            "a_des = Kp_p·e_p + Kd_p·e_v + a_ref　，　T = m₀·|a_des + g·e_z|　，"
            "φ_d = atan2(a_y, a_z)，θ_d = atan2(−a_x, √(a_y²+a_z²))\n"
            "ψ̇_des = k_ψ·e_ψ + ψ̇_ref　（偏航角速率前馈，消除圆形任务的固定滞后）", size=11.5)

    bullets(s, Inches(0.55), Inches(3.35), Inches(12.25), [
        ("位置环增益", "Kp_p = 4.0，Kd_p = 3.6，加速度限幅 5 m/s²；按临界阻尼思路整定，避免超调"),
        ("双矢量法解算姿态", "由期望推力方向与期望机头方向构造期望旋转矩阵，再提取滚转/俯仰角——比逐个欧拉角反解更稳健"),
        ("为什么必须加两路前馈", "纯比例偏航在圆形任务上有约 0.47rad 的固定滞后（需持续 1.05 rad/s 偏航），"
                            "加入 ψ̇_ref 前馈后 circle 误差从 0.107m 降到 0.0247m"),
        ("公平性设定", "PID 同样只知道标称参数（m₀=1kg、f_max=6N），与学习型策略的信息条件完全一致——"
                   "它并不“作弊”知道真实质量或电机效率"),
    ], size=12, gap=6)
    box(s, Inches(0.55), Inches(5.95), Inches(12.25), Inches(0.62),
        "教师可用性：PID 的标称性能（悬停 4.8mm、圆形 24mm）已经足够好，"
        "因此可以安全地用它生成示范数据——这是后续模仿学习成立的前提",
        LIGHT, text_color=PRIMARY, size=11.5)
    footer(s, pg)

    # ------------------------------------------------ 12 方法② BC
    s = new(prs); pg += 1
    title_bar(s, "方法 ②：行为克隆 + DAgger 数据聚合（主线方法）", "Behavior Cloning with Dataset Aggregation")
    formula(s, Inches(0.55), Inches(1.08), Inches(6.05), Inches(0.62),
            "L(θ) = E_(s,a*)~D [ |π_θ(s) − a*|² ]", size=13)
    formula(s, Inches(6.75), Inches(1.08), Inches(6.05), Inches(0.62),
            "π_θ(a|s) = N( μ_θ(s), σ² )，σ 仅用于 RL 微调", size=12)
    bullets(s, Inches(0.55), Inches(1.9), Inches(6.1), [
        ("网络结构", "MLP 21→128→128→4，ReLU + 输出层 gain=0.01（初始输出≈0，即悬停杆量）"),
        ("训练配置", "Adam lr=1e-3 + 余弦退火，batch=1024，6000 次迭代，torch.manual_seed(0) 固定"),
        ("数据规模", "每任务 60 回合 ≈ 3 万条 (s, a) 对"),
        ("为什么用 MLP 不用 RNN", "任务本身是马尔可夫的（观测已含 v_ref、yawrate_ref 等前馈项），不需要历史记忆"),
    ], size=11.5, gap=6)

    bullets(s, Inches(6.75), Inches(1.9), Inches(6.05), [
        ("纯 BC 的致命问题", "协变量偏移：训练数据都落在教师轨迹上，一旦策略自己飞偏，观测分布就跑到训练集之外，误差会累积发散"),
        ("DAgger 式解决", "采集时故意让初始状态偏离 ±0.15m、动作加 0.09 噪声，使偏离状态也有正确标签 → 学到“如何纠偏”而不只是“如何保持”"),
        ("迭代 3 轮", "每轮用上一轮策略飞、由 PID 打标签、并入数据集重训"),
        ("为什么用确定性评估", "评估时取 σ→0 的均值动作，排除探索噪声干扰，保证与 PID 公平对比"),
    ], size=11.5, gap=6)
    box(s, Inches(0.55), Inches(5.55), Inches(12.25), Inches(0.55),
        "BC 的理论上限就是教师：监督学习最小化的是与教师动作的偏差，不可能凭空超越教师的最优性——这一判断被后面的鲁棒性实验直接验证",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11.5)
    box(s, Inches(0.55), Inches(6.25), Inches(12.25), Inches(0.5),
        "BC-DR 变体：同样的流程，但示范数据在域随机化环境下采集（质量/电机/延迟/噪声/风全开），用来检验“数据多样性”能否换来鲁棒性",
        LIGHT, text_color=PRIMARY, size=11.5)
    footer(s, pg)

    # ------------------------------------------------ 13 方法③ PPO
    s = new(prs); pg += 1
    title_bar(s, "方法 ③：PPO 从零实现（强化学习对照）", "PPO — Proximal Policy Optimization")
    formula(s, Inches(0.55), Inches(1.08), Inches(6.05), Inches(1.0),
            "L_clip(θ) = E[ min( r_t·Â_t ,\n  clip(r_t, 1−ε, 1+ε)·Â_t ) ]\nr_t = π_θ(a_t|s_t) / π_old(a_t|s_t)", size=11.5)
    formula(s, Inches(6.75), Inches(1.08), Inches(6.05), Inches(1.0),
            "Â_t = Σ (γλ)^l · δ_(t+l)\nδ_t = r_t + γV(s_(t+1)) − V(s_t)\n（GAE 优势估计，λ=0.95）", size=11.5)
    bullets(s, Inches(0.55), Inches(2.3), Inches(6.1), [
        ("裁剪替代目标", "把新旧策略比值限制在 [1−ε,1+ε]（ε=0.2），防止单次更新步子过大导致策略崩塌"),
        ("联合损失", "L = −L_clip + 0.5·MSE(V, R̂) − c_ent·H(π)"),
        ("动作分布", "tanh 压缩高斯：a = tanh(z)，z~N(μ,σ)；log π 需含 tanh 的雅可比修正项"),
        ("采样配置", "rollout 2048 步 × 10 epochs × minibatch 256，梯度裁剪 0.5"),
    ], size=11.5, gap=6)
    box(s, Inches(6.75), Inches(2.3), Inches(6.05), Inches(1.05),
        "与 BC 的关键区别\nBC 有“标准答案”（教师的动作），PPO 只有标量奖励。\n"
        "所以 PPO 只能靠“试探”来发现该往哪飞，探索噪声本身就是主要风险源。",
        LIGHT, text_color=PRIMARY, size=11, bold=False)
    rows = [["试过的动作空间架构", "结果"],
            ["电机油门 4 维 / 50Hz", "hover 可收敛（0.04m），circle/eight 100% 坠机"],
            ["角速率指令 3+1 维", "同上，动态任务仍 100% 坠机"],
            ["杆量 4 维（最终采用）", "hover 收敛；circle/eight 仍未收敛"],
            ["从零学习（无 BC 预热）", "任何配置下都未收敛"]]
    add_table(s, Inches(6.75), Inches(3.6), Inches(6.05), rows,
              widths=[Inches(3.5), Inches(2.55)], size=9.5, head=10, row_h=0.42)
    txt(s, Inches(0.55), Inches(5.05), Inches(6.05), Inches(1.6),
        "从零实现的工程细节：\n"
        "· CPU 推理（网络太小，GPU 反而更慢）\n"
        "· 观测在线标准化，采样时归一化并缓存原始值\n"
        "· 优势项标准化、梯度裁剪、学习率线性衰减\n"
        "· 约 1000 环境步/秒（i5-11400H）",
        size=11, color=DARK, spacing=1.35)
    footer(s, pg)

    # ------------------------------------------------ 14 工程难点
    s = new(prs); pg += 1
    title_bar(s, "从调试中沉淀的五个关键工程问题", "Engineering Pitfalls（这部分占了整个项目一半时间）")
    items = [
        ("① 观测归一化统计量与采样分布不一致",
         "在 _update 里用“更新后”的 RunningNorm 重算旧策略 log 概率，而动作是“更新前”的统计量采样的 → 重要性采样比从第一步就不为 1，裁剪目标失效。改为采样时归一化并缓存。"),
        ("② 初始状态没对齐参考轨迹",
         "reset() 把无人机放在原点，而圆形轨迹在 t=0 的参考点已在 (0.8, 0, 1.0) → 开场就是 0.9m 位置阶跃，策略立刻饱和翻覆。改为在参考轨迹上初始化。"),
        ("③ 转动惯量偏小 3 倍",
         "I=diag(4.5e-3,...) 使力矩权限高达 427 rad/s²，一个控制周期就能改变 8.5 rad/s。改为按 4×0.15kg@0.16m 估算的 diag(1.3e-2, 1.3e-2, 2.4e-2)。"),
        ("④ 风扰 OU 过程未受开关控制",
         "标称工况下每步仍在注入随机风。验证方法：零动作测试下无人机自己飘到 x=−3.0m 越界。修复后 PID 悬停误差改善 10 倍。"),
        ("⑤ 探索噪声尺度过大",
         "σ=0.165 意味着探索时姿态 ±11° 抖动，仅噪声本身就把回合回报打到 −2899。降到 σ≈0.03 后 PPO 才拿到有效样本。"),
    ]
    y = Inches(1.15)
    for head, body in items:
        box(s, Inches(0.5), y, Inches(0.5), Inches(0.95), "", LIGHT, line=PRIMARY)
        txt(s, Inches(0.62), y + Inches(0.22), Inches(0.3), Inches(0.4), "⚠",
            size=13, color=ACCENT, align=PP_ALIGN.CENTER)
        txt(s, Inches(1.15), y, Inches(11.7), Inches(0.32), head,
            size=12.5, bold=True, color=ACCENT)
        txt(s, Inches(1.15), y + Inches(0.33), Inches(11.7), Inches(0.6),
            body, size=10.5, color=DARK, spacing=1.25)
        y += Inches(1.1)
    footer(s, pg)

    # ------------------------------------------------ 15 实验设置
    s = new(prs); pg += 1
    title_bar(s, "实验设计与评价协议", "Experimental Setup")
    rows = [["实验", "内容", "规模", "指标"],
            ["实验一\n精度主对比", "3 任务 × {PID, BC, PPO}", "每格 10 回合\nseed=7", "位置 RMSE\n坠机率"],
            ["实验二\n鲁棒性矩阵", "8 种单因素扰动 × {PID, BC, BC-DR}", "2 任务 × 8 扰动\n= 48 组", "位置 RMSE"],
            ["实验三\nRL 收敛性", "PPO（从零 / BC 预热）× 3 任务", "每任务 8 万步", "位置误差\n回合回报"]]
    add_table(s, Inches(0.55), Inches(1.15), Inches(12.25), rows,
              widths=[Inches(2.0), Inches(5.3), Inches(2.6), Inches(2.35)],
              size=11, head=12, row_h=0.62)
    bullets(s, Inches(0.55), Inches(3.4), Inches(12.25), [
        ("RMSE 定义", "RMSE = √( (1/T)·Σ |p_t − p_ref(t)|² )，对整回合 501 步统计，单位米"),
        ("坠机率", "任一终止条件触发即记为该回合失败；坠机回合的 RMSE 按截至坠机的步数计算（不剔除，避免美化结果）"),
        ("为什么用固定 seed", "深度 RL 对随机种子极敏感。为保证可复现，主对比统一种子；鲁棒性实验每组 10 回合取平均"),
        ("硬件", "i5-11400H + RTX 3050 Ti (4GB) + 16GB；由于网络很小（21→128→128→4），全程 CPU 训练更快"),
        ("训练预算", "BC 6000 次迭代约 2 分钟；PPO 每任务 8 万步约 80 秒"),
    ], size=11.5, gap=6)
    footer(s, pg)

    # ------------------------------------------------ 16 结果① 主对比
    s = new(prs); pg += 1
    title_bar(s, "结果 ①：三类任务的跟踪精度主对比", "Results — Main Comparison")
    pic(s, FIG / "fig4_main_comparison.png", Inches(0.3), Inches(1.0), Inches(7.6), Inches(3.9))
    rows = [["任务", "PID", "BC", "PPO"]]
    for task, cn in [("hover", "悬停"), ("circle", "圆形"), ("eight", "8字")]:
        r = [cn]
        for algo in ["PID", "BC", "PPO"]:
            v = get(main_df, task, algo)
            r.append("—" if v is None else f"{v:.4f}")
        rows.append(r)
    add_table(s, Inches(8.15), Inches(1.15), Inches(4.7), rows,
              widths=[Inches(0.95), Inches(1.25), Inches(1.25), Inches(1.25)],
              size=10, head=10.5, row_h=0.36, hl_rows=(2, 3))
    txt(s, Inches(8.15), Inches(3.0), Inches(4.7), Inches(0.35),
        "单位：位置 RMSE (m)，越低越好；高亮行为动态任务", size=9, color=GRAY)
    box(s, Inches(8.15), Inches(3.45), Inches(4.7), Inches(1.5),
        "坠机率\nPID：0% / 0% / 0%\nBC：0% / 0% / 0%\nPPO：0% / 100% / 100%",
        LIGHT, text_color=PRIMARY, size=11, bold=False)
    txt(s, Inches(0.4), Inches(5.15), Inches(12.4), Inches(1.7),
        "读法：① 悬停上 BC 与 PID 完全一致（都是 4.8mm）——说明模仿学习能精确复现教师的稳态行为；"
        "② 圆形上 BC 是 PID 的 3 倍误差（72mm vs 24mm）——因为圆形需要持续偏航与侧向加速，"
        "任何微小的动作偏差都会被积分为轨迹滞后；③ 8 字上 BC 反而只差 17%——因为 8 字速度更慢（周期 10s），对前馈精度要求低；"
        "④ PPO 在两类动态任务上 100% 坠机，不是精度问题而是稳定性问题。",
        size=11.5, color=DARK, spacing=1.5)
    footer(s, pg)

    # ------------------------------------------------ 17 结果② 轨迹
    s = new(prs); pg += 1
    title_bar(s, "结果 ②：轨迹跟踪效果可视化", "Results — Trajectory Tracking (Top View)")
    pic(s, FIG / "fig5_trajectory.png", Inches(0.9), Inches(1.0), Inches(5.6), Inches(5.6))
    bullets(s, Inches(6.9), Inches(1.3), Inches(6.0), [
        ("PID（深蓝）", "几乎完全贴合参考虚线，肉眼难分辨——圆形 RMS 误差 2.4cm 对应约 0.75% 的轨迹半径"),
        ("BC（红色）", "整体形状正确、无发散，但表现为沿轨迹方向的“相位滞后”：转弯段外扩、直线段内收"),
        ("滞后的来源", "模仿学习的动作是教师动作的平滑近似（MLP 表达能力有限），微小的推力偏差经双积分累积成位置偏差"),
        ("为什么没有崩溃", "DAgger 聚合让策略见过“偏了之后怎么办”，所以偏差被稳定地控制在厘米级而不是发散"),
    ], size=11.5, gap=7)
    box(s, Inches(6.9), Inches(4.55), Inches(6.0), Inches(1.0),
        "对比 PID 的“模型前馈”：PID 直接用 a_ref 解析算出所需推力，"
        "而网络只能从数据里隐式逼近这个映射——这是模仿学习精度略输的根本原因。",
        LIGHT, text_color=PRIMARY, size=11, bold=False)
    footer(s, pg)

    # ------------------------------------------------ 18 结果③ 鲁棒性
    s = new(prs); pg += 1
    title_bar(s, "结果 ③：鲁棒性矩阵 —— 本文的核心结论", "Results — Robustness under Distribution Shift")
    pic(s, FIG / "fig6_robustness.png", Inches(0.3), Inches(1.0), Inches(12.7), Inches(3.85))
    bullets(s, Inches(0.4), Inches(4.95), Inches(12.45), [
        ("PID 对参数漂移极敏感", "电机效率降到 0.85（退化 15%）→ 悬停误差从 4.8mm 放大 82 倍到 396mm；质量 ±20% → 约 450mm"),
        ("但 PID 对延迟和噪声意外地稳", "60ms 延迟下误差仍是 4.8mm、IMU 噪声 σ=0.05 下 4.0mm——因为它是纯反馈结构，延迟只影响相位裕度而不改变稳态"),
        ("BC 在多数扰动下退化更严重", "质量 −20% 时 0.926m（PID 的 2 倍）、电机不均时 0.488m（PID 的 2.5 倍）→ 模仿学习继承但不超越教师的鲁棒性"),
        ("BC-DR 部分场景反超", "质量 −20%、电机不均等场景下 BC-DR 与 PID 持平甚至更好（0.199 vs 0.199），"
                          "但圆形任务整体更差（0.616m）——因为教师在 DR 环境下本身就在失效，示范质量下降"),
        ("风扰是共同的软肋", "三种方法误差都在 0.85~1.28m，全部远超其他场景——说明常值+OU 阵风需要积分环节或扰动观测器，而非更强的拟合能力"),
    ], size=10.5, gap=4)
    footer(s, pg)

    # ------------------------------------------------ 19 结果④ PPO 失败
    s = new(prs); pg += 1
    title_bar(s, "结果 ④：PPO 的收敛性问题（负结果分析）", "Results — Why PPO Failed on Dynamic Tasks")
    pic(s, FIG / "fig7_ppo_curves.png", Inches(0.3), Inches(1.0), Inches(8.0), Inches(3.6))
    bullets(s, Inches(8.5), Inches(1.15), Inches(4.4), [
        ("悬停：能收敛", "位置误差 0.127 → 0.047m，回合回报 −? → 48.3，回合长度跑满 501 步"),
        ("圆形：持续发散", "误差 0.87 → 1.65m，回报 −460 → −1200，越训越差"),
        ("不是调参问题", "4 种动作空间、多组超参、BC 预热初始化都试过，动态任务始终 100% 坠机"),
    ], size=10.5, gap=6)
    rows = [["失效机理", "具体表现"],
            ["窄可行域", "姿态超过 1rad 即坠机；σ=0.03 的高斯噪声在 20ms 周期上仍足以在几步内累积到翻覆"],
            ["时间尺度错配", "姿态时间常数 167ms、控制周期 20ms，策略要在 8 步内完成一次有效的姿态-推力协调"],
            ["奖励与终止耦合", "坠机 −5 相对每步 −1 量级不够显著，策略缺乏“避免边界”的梯度信号"],
            ["on-policy 样本效率", "每轮 rollout 用完即弃，8 万步只够探索极小的状态邻域"]]
    add_table(s, Inches(0.4), Inches(4.8), Inches(12.5), rows,
              widths=[Inches(2.6), Inches(9.9)], size=10, head=10.5, row_h=0.42)
    footer(s, pg)

    # ------------------------------------------------ 20 讨论
    s = new(prs); pg += 1
    title_bar(s, "讨论：为什么学习型策略没能超过 PID", "Discussion — 三个层次的原因")
    items = [
        ("层次一：信息结构",
         "PID 里写着“a_des 直接由误差和参考加速度算出”，这是把被控对象的积分器结构显式编码进了控制器。"
         "神经网络只能从有限数据里隐式逼近这个映射，逼近误差会被双积分放大。"
         "→ 结论：在模型已知、结构清晰的场景，结构化方法有天然优势。"),
        ("层次二：数据覆盖",
         "示范数据只覆盖教师轨迹附近的窄管状区域。一旦部署时质量变化 20%，真实状态就跑到管外，"
         "策略只能外推——而外推正是神经网络的弱项。域随机化能扩展覆盖，但示范质量随之下降（教师在扰动下也在失效）。"
         "→ 结论：模仿学习的鲁棒性上限受制于教师，而不是数据量。"),
        ("层次三：优化目标错配",
         "BC 最小化的是“动作的 L2 距离”，但任务关心的是“轨迹的 RMSE”。"
         "动作空间里的 1% 误差，在圆形轨迹上会累积成相位滞后。"
         "→ 结论：应该直接用轨迹级损失（如可微仿真 + 轨迹优化），而不是动作级监督。"),
    ]
    y = Inches(1.15)
    for head, body in items:
        box(s, Inches(0.5), y, Inches(2.35), Inches(1.2), head, PRIMARY, size=12)
        txtmid(s, Inches(3.05), y, Inches(9.8), Inches(1.2),
               body, size=11.5, color=DARK, spacing=1.5)
        y += Inches(1.62)
    box(s, Inches(0.5), Inches(6.35), Inches(12.35), Inches(0.6),
        "一句话总结：本任务里“模型已知 + 结构清晰 + 动态快”，恰好落在经典控制的优势区、学习方法的劣势区。"
        "要让学习占优，需要换到模型未知、扰动复杂、或高频不可解析的场景。",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11)
    footer(s, pg)

    # ------------------------------------------------ 21 结论
    s = new(prs); pg += 1
    title_bar(s, "结论、局限与展望", "Conclusions")
    bullets(s, Inches(0.55), Inches(1.1), Inches(12.25), [
        ("结论 1 · 可行性", "行为克隆可以从零训练出一个神经网络制导律，在悬停任务上达到与串级 PID 完全相同的精度（4.8mm）、零坠机"),
        ("结论 2 · 精度边界", "动态任务上 BC 比 PID 差 3 倍以内（圆形 72mm vs 24mm），且不随训练轮数继续改善——受限于动作级监督与网络容量"),
        ("结论 3 · 鲁棒性边界", "BC 在质量/电机扰动下的退化比 PID 更严重（最多 2.5 倍），验证了“模仿学习继承但不超越教师”的判断；BC-DR 能改善部分场景但整体不占优"),
        ("结论 4 · 端到端 RL", "PPO 在悬停上可收敛但在动态任务上持续发散，暴露了窄可行域 + 高频动态下 on-policy 探索的结构性困难"),
        ("结论 5 · 方法论", "在模型已知、动态快的控制问题上，结构化经典控制仍是强基线；学习方法的合理定位是“未知/难建模部分的补偿器”，而不是全盘替代"),
    ], size=11.5, gap=7)
    box(s, Inches(0.5), Inches(3.72), Inches(6.05), Inches(2.55),
        "局限\n\n· 自研仿真未建模气动干扰、地面效应\n· 电机推力饱和与温漂未考虑\n"
        "· 未做硬件在环（HIL）或实机验证\n· PPO 仅在单机、单任务上试验\n· 未尝试并行环境加速采样",
        LIGHT, text_color=PRIMARY, size=10.5, bold=False)
    box(s, Inches(6.75), Inches(3.72), Inches(6.05), Inches(2.55),
        "后续工作\n\n· 残差学习：a = a_PID + α·π_θ(s)，保证不低于基线\n"
        "· 可微仿真 + 轨迹级损失，替代动作级监督\n· 并行环境（16 进程）提升 PPO 采样吞吐\n"
        "· 迁移到 PX4 SITL / Gazebo 做硬件在环\n· 引入积分环节或扰动观测器处理常值风",
        RGBColor(0xEF, 0xF6, 0xF0), text_color=GREEN, size=10.5, bold=False)
    footer(s, pg)

    # ------------------------------------------------ 22 谢谢
    s = new(prs); pg += 1
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.fill.solid(); bg.fill.fore_color.rgb = PRIMARY
    bg.line.fill.background(); bg.shadow.inherit = False
    txt(s, Inches(0.85), Inches(2.4), Inches(11.6), Inches(1.2),
        "谢谢！敬请批评指正", size=38, bold=True, color=WHITE,
        align=PP_ALIGN.CENTER)
    bd = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(3.85),
                            Inches(2.3), Inches(0.05))
    bd.fill.solid(); bd.fill.fore_color.rgb = ACCENT
    bd.line.fill.background(); bd.shadow.inherit = False
    txt(s, Inches(0.85), Inches(4.2), Inches(11.6), Inches(1.6),
        "代码与全部实验可复现\nsrc/quadenv.py → src/pid.py → src/bc_pretrain.py → src/evaluate.py → src/make_figures.py",
        size=13, color=RGBColor(0xC3, 0xD1, 0xE8), align=PP_ALIGN.CENTER, spacing=1.6)

    prs.save(str(OUT))
    print(f"详细版 PPT 已生成: {OUT}")
    print(f"共 {pg} 页")
    return pg


# ======================================================================
def build_short(prs):
    """5 分钟汇报版：12 页，每页约 25 秒"""
    pg = 0
    mp = MET / "main_results.csv"
    rp = MET / "robust_results.csv"
    main_df = pd.read_csv(mp) if mp.exists() else None
    rob_df = pd.read_csv(rp) if rp.exists() else None

    # ---------------- 1 封面 ----------------
    s = new(prs); pg += 1
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.fill.solid(); bg.fill.fore_color.rgb = PRIMARY
    bg.line.fill.background(); bg.shadow.inherit = False
    cover_logo(s, badge=True)
    bd = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.42), SW, Inches(0.055))
    bd.fill.solid(); bd.fill.fore_color.rgb = ACCENT
    bd.line.fill.background(); bd.shadow.inherit = False
    txt(s, Inches(0.85), Inches(2.72), Inches(11.6), Inches(1.5),
        "四旋翼无人机轨迹跟踪的\n模仿学习与控制方法对比研究",
        size=32, bold=True, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.35)
    txt(s, Inches(0.85), Inches(4.62), Inches(11.6), Inches(0.9),
        "自研六自由度仿真 · 行为克隆 + DAgger · PPO 对照 · 域随机化鲁棒性评估",
        size=14, color=RGBColor(0xC3, 0xD1, 0xE8), align=PP_ALIGN.CENTER)
    txt(s, Inches(0.85), Inches(5.4), Inches(11.6), Inches(1.4),
        "机器学习课程项目汇报\n汇报人：王良臣　|　控制工程　|　2026 年 12 月",
        size=15, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.6)

    # ---------------- 2 背景与核心问题 ----------------
    s = new(prs); pg += 1
    title_bar(s, "研究背景：为什么这是个难题", "Background & Research Question")
    bullets(s, Inches(0.55), Inches(1.12), Inches(7.4), [
        ("欠驱动耦合", "4 个推力控制 6 个自由度，位置必须靠“先倾斜再产生水平分力”间接实现"),
        ("强非线性快动态", "姿态回路时间常数 167ms，控制周期只有 20ms"),
        ("参数不确定", "载荷变化、四轴电机效率不一致且随老化衰减、链路延迟数十毫秒"),
        ("经典控制的结构性局限", "PID 增益按标称模型整定，参数一漂移前馈就失配"),
    ], size=13, gap=11)
    box(s, Inches(8.3), Inches(1.12), Inches(4.5), Inches(1.6),
        "核心研究问题\n\n学习方法能否在轨迹跟踪上\n追平甚至超过 PID，\n且在参数漂移下更鲁棒？",
        PRIMARY, size=12.5, bold=False)
    box(s, Inches(8.3), Inches(2.95), Inches(4.5), Inches(2.35),
        "本文的答案（4 条）\n\n① 悬停：追平（4.8mm）\n"
        "② 动态任务：差 3 倍以内\n③ 鲁棒性：未超越教师\n④ 端到端 PPO：未收敛",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11.5, bold=False)
    txt(s, Inches(0.55), Inches(3.3), Inches(7.4), Inches(2.4),
        "为什么这个设定值得做：\n"
        "· 无人机是控制学科最典型的“模型已知、结构清晰、动态极快”的对象\n"
        "· 恰好是经典控制的优势区、学习方法的劣势区\n"
        "· 因此“学习能不能赢”本身是一个有信息量的实验，而不是必然结论",
        size=11.5, color=GRAY, spacing=1.6)
    box(s, Inches(0.5), Inches(6.0), Inches(12.33), Inches(0.62),
        "一句话：本文要回答的不是“能不能飞”，而是“学出来的控制器比设计出来的差在哪、差多少、为什么差”。",
        LIGHT, text_color=PRIMARY, size=12)
    footer(s, pg)

    # ---------------- 3 项目定位 ----------------
    s = new(prs); pg += 1
    title_bar(s, "项目定位：与常见课程案例的区别", "What Makes This Different")
    rows = [["维度", "典型案例", "本项目"],
            ["数据来源", "Gym / MuJoCo 现成环境或现成数据集", "自研六自由度仿真，物理参数与内环全部自写"],
            ["控制接口", "直接把电机油门交给策略（真机不可行）", "学“杆量”，与 PX4 遥控指令语义一致"],
            ["算法", "调用 stable-baselines3 一行 import", "BC / DAgger / PPO 全部从零用 PyTorch 实现"],
            ["评价", "一条学习曲线、单一工况", "3 任务 × 3 算法 × 8 扰动 = 96 组评估"],
            ["结论取向", "展示“我的方法更好”", "如实报告 PPO 未收敛并给机理分析"]]
    add_table(s, Inches(0.55), Inches(1.12), Inches(12.25), rows,
              widths=[Inches(1.5), Inches(4.9), Inches(5.85)],
              size=10.5, head=11.5, row_h=0.66)
    box(s, Inches(0.55), Inches(5.1), Inches(6.0), Inches(0.85),
        "约 2000 行 Python，环境 / 算法 / 训练 / 评估 / 绘图全链路可复现",
        LIGHT, text_color=PRIMARY, size=11.5)
    box(s, Inches(6.75), Inches(5.1), Inches(6.05), Inches(0.85),
        "换任务只改参考轨迹函数；换机体只改物理参数，算法层不动",
        LIGHT, text_color=PRIMARY, size=11.5)
    txt(s, Inches(0.55), Inches(6.15), Inches(12.25), Inches(0.6),
        "差异化不在“用了什么算法”，而在“接口是否工程可行、评价是否成体系、结论是否诚实”。",
        size=11.5, color=GRAY)
    footer(s, pg)

    # ---------------- 4 问题建模 ----------------
    s = new(prs); pg += 1
    title_bar(s, "问题建模：马尔可夫决策过程", "Problem Formulation")
    formula(s, Inches(0.55), Inches(1.08), Inches(12.25), Inches(0.5),
            "MDP = < S, A, P, r, γ >　；　目标：求 π*(a|s) 最大化  J(π) = E[ Σ γ^t · r(s_t, a_t) ]",
            size=13)
    rows = [["要素", "定义", "维度"],
            ["观测 s", "位置误差3 + 速度误差3 + 欧拉角3 + 角速度/5 的 3 + 偏航误差1\n"
                      "+ 参考偏航角速率1 + 参考速度3 + 上一步动作4", "21 维"],
            ["动作 a", "杆量：总推力系数 / 期望滚转角 / 期望俯仰角 / 期望偏航角速率", "[-1,1] 四维"],
            ["奖励 r", "−|e_p|² −0.1|e_v|² −0.05(φ²+θ²) −0.03e_ψ² −0.02|ω|² −0.05|Δu|² +0.1；坠机 −5", "标量"],
            ["终止", "高度<0.05m / 越界 3.5m / |φ|或|θ|>1.0 rad", "坠机判定"]]
    add_table(s, Inches(0.55), Inches(1.78), Inches(12.25), rows,
              widths=[Inches(1.15), Inches(9.35), Inches(1.75)],
              size=10.5, head=11.5, row_h=0.6)
    bullets(s, Inches(0.55), Inches(4.5), Inches(12.25), [
        ("观测里为什么要放 v_ref 和 yawrate_ref", "让策略能做前馈——提前知道轨迹要往哪走、机头要转多快，而不是纯靠误差追"),
        ("为什么动作是杆量而不是电机油门", "真实飞控的 200Hz 内环不会交给神经网络；学外环制导律才有工程可行性"),
        ("为什么必须加 |Δu|² 惩罚", "不加时策略会学出“隔步反相”的高频抖振，平均力矩≈0 却持续激励姿态形成极限环"),
    ], size=11.5, gap=6)
    footer(s, pg)

    # ---------------- 5 数据特点① ----------------
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ①：自研仿真与分层控制架构", "Data — Simulator & Control Stack")
    pic(s, FIG / "fig1_architecture.png", Inches(0.3), Inches(1.0), Inches(7.5), Inches(3.95))
    bullets(s, Inches(7.95), Inches(1.05), Inches(4.9), [
        ("刚体动力学", "ṗ=v；v̇=R·[0,0,Σf]/m − g·e_z − k_v·v；I·ω̇=τ−ω×(Iω)"),
        ("电机一阶滞后", "τ_m=20ms，刻画真实电机响应"),
        ("RK4 积分", "dt=20ms，保证长回合数值稳定"),
        ("数据来源", "无外部数据集，每回合自采样 501 个 (s,a,r,s')"),
        ("物理参数", "m=1.0kg，I=diag(1.3e-2,1.3e-2,2.4e-2)，臂长 0.16m，单电机 6N"),
    ], size=10.5, gap=5)
    box(s, Inches(0.5), Inches(5.15), Inches(12.33), Inches(0.62),
        "分层设计的意义：内环 200Hz 由 PID 与学习型策略共用，两者只在“外环制导律”上不同 → 性能差异可干净归因于制导律",
        LIGHT, text_color=PRIMARY, size=11.5)
    box(s, Inches(0.5), Inches(5.95), Inches(12.33), Inches(0.62),
        "开环不稳定实证：随机策略平均仅存活 11 步（0.22 秒）即姿态失控坠机 → 控制律必须被学出来或设计出来",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11.5)
    footer(s, pg)

    # ---------------- 6 数据特点② ----------------
    s = new(prs); pg += 1
    title_bar(s, "数据特点 ②：任务轨迹与观测/参数分布", "Data — Tasks, Observations, Randomization")
    pic(s, FIG / "fig2_tasks.png", Inches(0.3), Inches(0.98), Inches(8.0), Inches(3.55))
    bullets(s, Inches(8.45), Inches(1.0), Inches(4.4), [
        ("hover 悬停", "定点保持，考核稳态精度，难度低"),
        ("circle 圆形", "R=0.8m、T=6s，需持续 1.05 rad/s 偏航，难度中"),
        ("eight 8字", "Lissajous 2:1、T=10s，交叉点曲率反转，难度高"),
        ("统一协议", "10 回合 × 501 步，报 RMSE 与坠机率"),
    ], size=10.5, gap=5)
    cards = [
        ("21 维观测", "误差/姿态/角速度\n参考前馈/上一步动作"),
        ("量级差 3 个数量级", "位置误差厘米级\n角速度弧度每秒级"),
        ("分布明显多峰", "稳态主模态 + \n加速段宽尾"),
        ("5 类扰动随机化", "质量/电机/延迟\n噪声/风扰"),
    ]
    x = Inches(0.5)
    for head, body in cards:
        box(s, x, Inches(4.32), Inches(2.92), Inches(1.5), f"{head}\n{body}",
            LIGHT, text_color=PRIMARY, size=10.5, bold=False)
        x += Inches(3.08)
    txt(s, Inches(0.5), Inches(6.05), Inches(12.35), Inches(0.55),
        "→ 量纲差异要求在线标准化；多峰分布解释了为什么“只覆盖在轨迹附近”的示范数据泛化能力有限。",
        size=11.5, color=GRAY)
    footer(s, pg)

    # ---------------- 7 方法总览 ----------------
    s = new(prs); pg += 1
    title_bar(s, "方法：三条技术路线", "Three Approaches")
    y = Inches(1.1)
    box(s, Inches(0.55), y, Inches(3.9), Inches(0.7), "① 串级 PID（基线 / 教师）",
        LIGHT, text_color=PRIMARY, line=PRIMARY, size=12.5)
    box(s, Inches(4.75), y, Inches(3.9), Inches(0.7), "② 行为克隆 + DAgger（主线）",
        PRIMARY, size=12.5)
    box(s, Inches(8.95), y, Inches(3.83), Inches(0.7), "③ PPO 强化学习（对照）",
        ORANGE, size=12.5)
    rows = [["", "① 串级 PID", "② 行为克隆 BC", "③ PPO"],
            ["训练信号", "不需要（人工整定）", "PID 教师给出的示范动作", "奖励函数"],
            ["所需数据", "0", "约 3 万条 (s, a) 对", "数十万步在线交互"],
            ["优化目标", "—", "min |π(s) − a_teacher|²", "max E[Σγ^t r]"],
            ["优势", "标称精度极高、可解释", "一次监督训练，稳定复现", "原则上可超越教师"],
            ["风险", "参数漂移即失效", "协变量偏移；上限=教师", "探索噪声大时直接坠机"]]
    add_table(s, Inches(0.55), Inches(2.0), Inches(12.25), rows,
              widths=[Inches(1.35), Inches(3.5), Inches(3.5), Inches(3.9)],
              size=10, head=11, row_h=0.5)
    box(s, Inches(0.55), Inches(5.5), Inches(12.25), Inches(0.62),
        "推进路径：先用 PID 建立可信基线 → 用 PID 当教师做模仿学习（主线）→ 再试端到端 PPO（对照）→ 最后横向比鲁棒性",
        LIGHT, text_color=PRIMARY, size=11.5)
    txt(s, Inches(0.55), Inches(6.3), Inches(12.25), Inches(0.6),
        "关键设定：PID 同样只知道标称参数（m0=1kg、f_max=6N），不“作弊”知道真实质量或电机效率——与学习型策略信息条件完全一致。",
        size=11, color=GRAY)
    footer(s, pg)

    # ---------------- 8 方法：BC + DAgger ----------------
    s = new(prs); pg += 1
    title_bar(s, "主线方法：行为克隆 + DAgger 数据聚合", "Main Method — Behavior Cloning")
    formula(s, Inches(0.55), Inches(1.08), Inches(7.4), Inches(0.6),
            "L(θ) = E_(s,a*)~D [ |π_θ(s) − a*|² ]　，　π：21 → 128 → 128 → 4 (ReLU)", size=12)
    box(s, Inches(8.3), Inches(1.08), Inches(4.5), Inches(0.6),
        "6000 次迭代 / batch 1024 / 每任务约 2 分钟", LIGHT,
        text_color=PRIMARY, size=11, bold=False)
    bullets(s, Inches(0.55), Inches(1.95), Inches(6.05), [
        ("为什么用 MLP", "任务本身马尔可夫（观测已含 v_ref、yawrate_ref 等前馈项），不需要历史记忆"),
        ("输出层 gain=0.01", "初始输出≈0，即悬停杆量——从“会悬停”开始学，收敛更快"),
        ("确定性评估", "评估取 σ→0 的均值动作，排除探索噪声，与 PID 公平对比"),
    ], size=11.5, gap=9)
    bullets(s, Inches(6.75), Inches(1.95), Inches(6.05), [
        ("纯 BC 的致命问题", "协变量偏移：训练数据都在教师轨迹上，一旦自己飞偏，观测就落到训练分布之外，误差累积发散"),
        ("DAgger 式解决", "采集时初始状态偏离 ±0.15m、动作加 0.09 噪声，使“偏了怎么纠”也有正确标签"),
        ("迭代 3 轮", "用上一轮策略飞 → PID 打标签 → 并入数据集重训"),
    ], size=11.5, gap=9)
    box(s, Inches(0.55), Inches(4.05), Inches(12.25), Inches(0.62),
        "BC 的理论上限就是教师：监督学习最小化的是与教师动作的偏差，不可能凭空超越教师的最优性——这一点被后面的鲁棒性实验直接验证",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11)
    box(s, Inches(0.55), Inches(4.85), Inches(12.25), Inches(0.55),
        "BC-DR 变体：同样流程，但示范数据在域随机化环境下采集（质量/电机/延迟/噪声/风全开）——检验“数据多样性”能否换来鲁棒性",
        LIGHT, text_color=PRIMARY, size=11)
    txt(s, Inches(0.55), Inches(5.7), Inches(12.25), Inches(1.2),
        "为什么不用 SAC：本任务上试过从零 SAC，样本效率太低（每条交互 4 次反传），8 万步内无有效进展，故聚焦 BC 与 PPO 两条线。\n\n"
        "工程投入说明：整个项目约一半时间花在调试上——观测归一化统计量与采样分布错位、初始状态未对齐参考轨迹、"
        "转动惯量偏小 3 倍、风扰 OU 过程未受开关控制（修好这一条 PID 悬停误差直接改善 10 倍）。",
        size=10.5, color=GRAY, spacing=1.5)
    footer(s, pg)

    # ---------------- 9 结果① 主对比 ----------------
    s = new(prs); pg += 1
    title_bar(s, "结果 ①：三类任务跟踪精度", "Results — Main Comparison")
    pic(s, FIG / "fig4_main_comparison.png", Inches(0.25), Inches(0.98), Inches(7.7), Inches(3.75))
    rows = [["任务", "PID", "BC", "PPO"]]
    for task, cn in [("hover", "悬停"), ("circle", "圆形"), ("eight", "8字")]:
        r = [cn]
        for algo in ["PID", "BC", "PPO"]:
            v = get(main_df, task, algo)
            r.append("—" if v is None else f"{v:.4f}")
        rows.append(r)
    add_table(s, Inches(8.2), Inches(1.1), Inches(4.65), rows,
              widths=[Inches(0.95), Inches(1.23), Inches(1.23), Inches(1.24)],
              size=10, head=10.5, row_h=0.34, hl_rows=(2, 3))
    txt(s, Inches(8.2), Inches(2.72), Inches(4.65), Inches(0.3),
        "位置 RMSE (m)，越低越好", size=9, color=GRAY)
    box(s, Inches(8.2), Inches(3.05), Inches(4.65), Inches(1.35),
        "坠机率\nPID  0% / 0% / 0%\nBC   0% / 0% / 0%\nPPO  0% / 100% / 100%",
        LIGHT, text_color=PRIMARY, size=10.5, bold=False)
    bullets(s, Inches(0.4), Inches(4.9), Inches(12.45), [
        ("悬停：完全追平", "4.8mm 与 PID 一致——模仿学习能精确复现教师的稳态行为"),
        ("圆形：3 倍误差", "72mm vs 24mm，因为要持续偏航与侧向加速，微小动作偏差被双积分成相位滞后"),
        ("8字：只差 17%", "周期更长（10s）速度更慢，对前馈精度要求低"),
    ], size=11, gap=5)
    footer(s, pg)

    # ---------------- 10 结果② 鲁棒性 ----------------
    s = new(prs); pg += 1
    title_bar(s, "结果 ②：鲁棒性矩阵 —— 核心结论", "Results — Robustness")
    pic(s, FIG / "fig6_robustness.png", Inches(0.25), Inches(0.98), Inches(12.8), Inches(3.75))
    bullets(s, Inches(0.4), Inches(4.85), Inches(12.45), [
        ("PID 对参数漂移极敏感", "电机效率降到 0.85（退化 15%）→ 悬停误差从 4.8mm 放大 82 倍到 396mm"),
        ("但 PID 对延迟和噪声意外稳", "60ms 延迟仍 4.8mm、IMU σ=0.05 仍 4.0mm——纯反馈结构，延迟只影响相位裕度",
         ),
        ("BC 退化更严重", "质量 −20% 时 0.926m（PID 的 2 倍）、电机不均 0.488m（2.5 倍）→ 继承但不超越教师"),
        ("风扰是共同软肋", "三种方法都在 0.85~1.28m，说明需要积分环节或扰动观测器，而不是更强的拟合能力"),
    ], size=10.5, gap=4)
    footer(s, pg)

    # ---------------- 11 讨论 ----------------
    s = new(prs); pg += 1
    title_bar(s, "讨论：为什么学习型策略没超过 PID", "Discussion — 三层原因")
    pic(s, FIG / "fig7_ppo_curves.png", Inches(0.3), Inches(1.0), Inches(6.3), Inches(2.6))
    box(s, Inches(0.35), Inches(3.75), Inches(6.2), Inches(0.75),
        "PPO 的负结果：悬停收敛（0.127→0.047m），\n圆形持续发散（0.87→1.65m，坠机 100%）",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=10.5, bold=False)
    txt(s, Inches(0.35), Inches(4.65), Inches(6.2), Inches(1.9),
        "不是调参问题：4 种动作空间、多组超参、\nBC 预热初始化都试过，动态任务始终坠机。\n\n"
        "机理：姿态超 1rad 即坠机（可行域极窄）\n+ 20ms 周期配 167ms 姿态时间常数\n+ on-policy rollout 用完即弃，样本效率不足",
        size=10.5, color=DARK, spacing=1.4)
    reasons = [
        ("信息结构", "PID 把“误差 → 加速度 → 推力”的积分器结构写进了控制器，网络只能从有限数据隐式逼近，逼近误差被双积分放大"),
        ("数据覆盖", "示范只覆盖教师轨迹附近的窄管；质量变化 20% 状态就跑出管外。随机化能扩覆盖，但示范质量随之下降"),
        ("目标错配", "BC 最小化动作 L2 距离，任务关心轨迹 RMSE。动作空间 1% 误差，在圆形轨迹上会累积成相位滞后"),
    ]
    y = Inches(1.0)
    for head, body in reasons:
        box(s, Inches(6.8), y, Inches(1.35), Inches(1.35), head, PRIMARY, size=11.5)
        txtmid(s, Inches(8.3), y, Inches(4.6), Inches(1.35), body,
               size=10.5, color=DARK, spacing=1.4)
        y += Inches(1.5)
    box(s, Inches(6.8), Inches(5.6), Inches(6.1), Inches(0.95),
        "本任务落在“模型已知+结构清晰+动态快”的经典控制优势区；\n要让学习占优，需换到模型未知或扰动复杂的场景",
        LIGHT, text_color=ACCENT, size=10.5, bold=False)
    footer(s, pg)

    # ---------------- 12 结论 ----------------
    s = new(prs); pg += 1
    title_bar(s, "结论与后续工作", "Conclusions")
    bullets(s, Inches(0.55), Inches(1.1), Inches(12.25), [
        ("可行性", "BC 从零训练出神经网络制导律，悬停精度与串级 PID 完全一致（4.8mm）、零坠机"),
        ("精度边界", "动态任务差 3 倍以内，且不随训练继续改善——受限于动作级监督与网络容量"),
        ("鲁棒性边界", "BC 在质量/电机扰动下退化比 PID 更严重（最多 2.5 倍），验证“继承但不超越教师”"),
        ("端到端 RL", "PPO 悬停可收敛、动态任务持续发散，暴露窄可行域 + 高频动态下 on-policy 探索的结构性困难"),
        ("方法论", "模型已知、动态快的控制问题，结构化经典控制仍是强基线；学习的合理定位是“难建模部分的补偿器”"),
    ], size=11.5, gap=6)
    box(s, Inches(0.5), Inches(3.85), Inches(6.05), Inches(2.3),
        "局限\n\n· 未建模气动干扰、地面效应\n· 电机推力饱和与温漂未考虑\n"
        "· 未做硬件在环或实机验证\n· 未尝试并行环境加速采样",
        LIGHT, text_color=PRIMARY, size=10.5, bold=False)
    box(s, Inches(6.75), Inches(3.85), Inches(6.05), Inches(2.3),
        "后续工作\n\n· 残差学习 a = a_PID + α·π(s)，保证不低于基线\n"
        "· 可微仿真 + 轨迹级损失，替代动作级监督\n· 并行环境提升 PPO 采样吞吐\n· 迁移 PX4 SITL 做硬件在环",
        RGBColor(0xEF, 0xF6, 0xF0), text_color=GREEN, size=10.5, bold=False)
    box(s, Inches(0.5), Inches(6.35), Inches(12.3), Inches(0.55),
        "谢谢！敬请批评指正　|　代码与全部实验可复现：quadenv.py → pid.py → bc_pretrain.py → evaluate.py",
        PRIMARY, size=12)
    footer(s, pg)

    prs.save(str(OUT_SHORT))
    print(f"5分钟版 PPT 已生成: {OUT_SHORT}")
    print(f"共 {pg} 页")
    return pg


def build(short=False):
    prs = Presentation()
    prs.slide_width, prs.slide_height = SW, SH
    if short:
        return build_short(prs)
    return build_full(prs)


if __name__ == "__main__":
    build(short=True)
    build(short=False)
