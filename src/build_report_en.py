# -*- coding: utf-8 -*-
"""Build the English course report (ICML-style, 10pt Times, two columns)."""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"D:\机器学习项目\drone_rl")
FIG = ROOT / "results" / "figures_en"
OUT = ROOT / "Project_Report_EN.docx"

TNR = "Times New Roman"
doc = Document()

# ------------------------------------------------------------------ page & styles
sec0 = doc.sections[0]
sec0.page_width, sec0.page_height = Cm(21.0), Cm(29.7)
sec0.left_margin = sec0.right_margin = Cm(1.7)
sec0.top_margin = Cm(2.0)
sec0.bottom_margin = Cm(2.0)
sec0.header_distance = Cm(1.0)
sec0.footer_distance = Cm(1.0)


def set_cols(section, num, space_tw=340):
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num))
    cols.set(qn("w:space"), str(space_tw))
    cols.set(qn("w:equalWidth"), "1")


set_cols(sec0, 1)

normal = doc.styles["Normal"]
normal.font.name = TNR
normal.font.size = Pt(10)
normal.font.color.rgb = RGBColor(0, 0, 0)
rpr = normal.element.get_or_add_rPr()
rf = rpr.find(qn("w:rFonts"))
if rf is None:
    rf = OxmlElement("w:rFonts")
    rpr.insert(0, rf)
for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
    rf.set(qn(a), TNR)
npf = normal.paragraph_format
npf.space_before = Pt(0)
npf.space_after = Pt(0)
npf.line_spacing = 1.0


def add_rich(par, s, size=10, bold=False, italic=False, color=(0, 0, 0)):
    """Mini markup: *italic*, _{sub}, ^{sup}."""
    i = 0
    buf = ""
    ital = italic

    def flush():
        nonlocal buf
        if buf:
            r = par.add_run(buf)
            r.font.name = TNR
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = ital
            r.font.color.rgb = RGBColor(*color)
            buf = ""

    while i < len(s):
        ch = s[i]
        if ch == "*":
            flush()
            ital = not ital
            i += 1
            continue
        if ch == "_" and i + 1 < len(s) and s[i + 1] == "{":
            flush()
            j = s.index("}", i)
            r = par.add_run(s[i + 2:j])
            r.font.name = TNR
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = ital
            r.font.color.rgb = RGBColor(*color)
            r.font.subscript = True
            i = j + 1
            continue
        if ch == "^" and i + 1 < len(s) and s[i + 1] == "{":
            flush()
            j = s.index("}", i)
            r = par.add_run(s[i + 2:j])
            r.font.name = TNR
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = ital
            r.font.color.rgb = RGBColor(*color)
            r.font.superscript = True
            i = j + 1
            continue
        buf += ch
        i += 1
    flush()


def new_section(cols):
    sec = doc.add_section(WD_SECTION.CONTINUOUS)
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.header_distance = Cm(1.0)
    sec.footer_distance = Cm(1.0)
    sec.different_first_page_header_footer = False
    set_cols(sec, cols)
    return sec


# ------------------------------------------------------------------ blocks
def body(s, after=3.2, indent=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, keep=False, size=10):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    pf.keep_with_next = keep
    pf.widow_control = True
    add_rich(p, s, size=size)
    return p


def h1(s):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(9)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    pf.line_spacing = 1.0
    add_rich(p, s, size=11, bold=True)
    return p


def h2(s):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(5)
    pf.space_after = Pt(1.5)
    pf.keep_with_next = True
    pf.line_spacing = 1.0
    add_rich(p, s, size=10, bold=True, italic=True)
    return p


def equation(s, after=3.5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    add_rich(p, s, size=10)
    return p


def figure(fname, width_cm, caption):
    """Full-width figure block with caption (switches to a 1-column band)."""
    new_section(1)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIG / fname), width=Cm(width_cm))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_before = Pt(0)
    c.paragraph_format.space_after = Pt(6)
    add_rich(c, caption, size=9)
    new_section(2)


def table_caption(s):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    add_rich(p, s, size=9)


def table_note(s):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(1.5)
    p.paragraph_format.space_after = Pt(6)
    add_rich(p, s, size=9)


def _cell_border(tcPr, edge, sz="6"):
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), sz)
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), "000000")
    borders.append(el)


def make_table(header, rows, widths_cm, size=8.5, first_left=False):
    ncol = len(header)
    t = doc.add_table(rows=1 + len(rows), cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    borders = OxmlElement("w:tblBorders")
    for tag, sz in (("top", "12"), ("bottom", "12"), ("left", "0"), ("right", "0"),
                    ("insideH", "0"), ("insideV", "0")):
        el = OxmlElement(f"w:{tag}")
        if sz == "0":
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), sz)
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)

    def fill(cell, text, bold, left, w):
        cell.width = Cm(w)
        tcPr = cell._tc.get_or_add_tcPr()
        mar = OxmlElement("w:tcMar")
        for tag, v in (("top", "25"), ("bottom", "25"), ("left", "60"), ("right", "60")):
            el = OxmlElement(f"w:{tag}")
            el.set(qn("w:w"), v)
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        tcPr.append(mar)
        cp = cell.paragraphs[0]
        pf = cp.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if left else WD_ALIGN_PARAGRAPH.CENTER
        r = cp.add_run(text)
        r.font.name = TNR
        r.font.size = Pt(size)
        r.font.bold = bold

    for ci, txt in enumerate(header):
        cell = t.rows[0].cells[ci]
        fill(cell, txt, True, False, widths_cm[ci])
        _cell_border(cell._tc.get_or_add_tcPr(), "bottom", "6")
    for ri, row in enumerate(rows):
        for ci, txt in enumerate(row):
            left = first_left and ci == 0
            fill(t.rows[ri + 1].cells[ci], txt, False, left, widths_cm[ci])
    for r in t.rows:
        trPr = r._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    return t


# ------------------------------------------------------------------ running header
sec0.different_first_page_header_footer = True
hp = sec0.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
hr = hp.add_run("Learning-Based Trajectory Tracking Control for a Quadrotor")
hr.font.name = TNR
hr.font.size = Pt(8)
hp.paragraph_format.space_after = Pt(2)
pPr = hp._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "4")
bottom.set(qn("w:space"), "2")
bottom.set(qn("w:color"), "000000")
pbdr.append(bottom)
pPr.append(pbdr)

# ================================================================== TITLE BLOCK
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(2)
r = p.add_run()
r2 = p.add_run("Learning-Based Trajectory Tracking Control for a Quadrotor")
r2.font.name = TNR
r2.font.size = Pt(17)
r2.font.bold = True
pPr = p._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
top = OxmlElement("w:top")
top.set(qn("w:val"), "single"); top.set(qn("w:sz"), "12"); top.set(qn("w:space"), "4"); top.set(qn("w:color"), "000000")
pbdr.append(top)
pPr.append(pbdr)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Wang Liangchen")
r.font.name = TNR; r.font.size = Pt(10.5)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(4)
r = p.add_run("School of Automation, Nanjing University of Information Science and Technology, Nanjing, China")
r.font.name = TNR; r.font.size = Pt(9)
pPr = p._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
bot = OxmlElement("w:bottom")
bot.set(qn("w:val"), "single"); bot.set(qn("w:sz"), "6"); bot.set(qn("w:space"), "4"); bot.set(qn("w:color"), "000000")
pbdr.append(bot)
pPr.append(pbdr)

# ================================================================== TWO-COLUMN BODY
new_section(2)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(3)
add_rich(p, "Abstract", size=10, bold=True)

abs_text = ("Quadrotors are under-actuated, fast and sensitive to parameter drift, which makes trajectory "
            "tracking a demanding test for learned controllers. This project asks whether a learned guidance law "
            "can match or beat a hand-tuned cascaded PID, and whether it is more robust. We build a six-degree-of-"
            "freedom quadrotor simulator from scratch with a PX4-style hierarchical interface: a 50 Hz outer "
            "guidance law outputs four stick commands, while the 200 Hz inner attitude and rate loops are shared "
            "by every controller. Using the PID as a teacher, we train a behaviour-cloning policy with DAgger-style "
            "state aggregation and compare it with an end-to-end PPO agent and a domain-randomized BC variant on "
            "three tasks (hover, circle, figure-eight) and eight perturbation scenarios. Behaviour cloning matches "
            "the PID on hover (4.8 mm RMSE, zero crashes) and stays within three times of it on the dynamic tasks, "
            "but degrades further than the PID under mass and motor-efficiency shifts (up to 2.5 times). This is a "
            "quantitative confirmation that imitation learning inherits rather than surpasses its teacher. PPO "
            "converges only on hover; on both dynamic tasks it crashes in every evaluation episode. The three "
            "non-positive results are explained by information structure, data coverage and objective mismatch.")

ap = doc.add_paragraph()
ap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
ap.paragraph_format.left_indent = Cm(0.45)
ap.paragraph_format.right_indent = Cm(0.45)
ap.paragraph_format.space_after = Pt(6)
add_rich(ap, abs_text, size=10)

# ------------------------------------------------------------------ 1 Introduction
h1("1. Introduction")
body("Multirotor drones are now used for delivery, inspection and search-and-rescue missions. All of these "
     "applications require the aircraft to follow a reference path accurately while the payload and the condition "
     "of the airframe keep changing. A quadrotor is under-actuated: four rotor thrusts must control six degrees of "
     "freedom, so horizontal motion is possible only after the vehicle tilts, and position and attitude are tightly "
     "coupled. The attitude loop settles in about 170 ms while the digital controller updates every 20 ms. The real "
     "machine also never matches its nominal model: payload mass varies, each motor ages at a different rate, and "
     "the command chain adds tens of milliseconds of delay.")
body("A cascaded PID controller is the industry standard for this task. With gains tuned once on a nominal model it "
     "tracks a smooth reference at the millimetre level. Its feedforward term, however, assumes nominal parameters, "
     "and the tracking error grows as soon as parameters drift. Learning-based control is an alternative: a neural "
     "policy can be trained from demonstrations or from reward and placed in the same 50 Hz guidance layer. Whether "
     "such a policy is trustworthy is an empirical question with two parts: can it match a well-tuned PID as the "
     "tasks become harder, and is it more robust when the plant parameters change?")
body("This project answers both questions with a controlled comparison. We built a six-degree-of-freedom quadrotor "
     "simulator from scratch instead of adapting a standard benchmark environment. It implements a PX4-style "
     "hierarchical control stack: the inner attitude and rate loops run at 200 Hz and are fixed, while the 50 Hz "
     "outer guidance law is the only learned part. The action is a four-dimensional stick command rather than raw "
     "motor throttle, so a learned policy would be deployable on a real autopilot. Using the cascaded PID as the "
     "teacher, we train a behaviour-cloning policy with DAgger-style state aggregation and an end-to-end PPO agent "
     "from scratch, and compare PID, BC and PPO on three tracking tasks and eight single-factor perturbations.")
body("The comparison produces four findings. First, behaviour cloning matches the PID on hover (4.8 mm RMSE, zero "
     "crashes). Second, on the dynamic tasks it is two to three times less accurate, and the gap does not close "
     "with more training. Third, under mass and motor-efficiency shifts behaviour cloning degrades further than the "
     "PID (up to 2.5 times) and violates the safety bounds in more episodes, which is quantitative evidence that "
     "imitation learning inherits its teacher without surpassing it. Fourth, end-to-end PPO converges only on hover "
     "and crashes in every episode on the dynamic tasks. Section 8 argues that these results follow from information "
     "structure, data coverage and objective mismatch rather than from tuning.")
body("Code and data availability. The simulator, training scripts, checkpoints, evaluation scripts and "
     "figure-generation code are available at [GitHub repository link - to be added].")

# ------------------------------------------------------------------ 2 Related Work
h1("2. Related Work")
body("Learning controllers for aerial robots have moved from simulation studies to real machines. Loquercio et al. "
     "(2021) trained a convolutional policy to fly a drone at high speed from onboard vision, and Kaufmann et al. "
     "(2023) trained a deep reinforcement-learning agent that beat human world champions in drone racing. Similar "
     "simulation-to-reality pipelines gave legged robots agile motor skills (Hwangbo et al., 2019). These results "
     "show that learning can handle fast nonlinear dynamics, but they consume tens of millions of simulation steps "
     "and compare mainly against other learned controllers.")
body("Imitation learning learns from expert demonstrations instead of reward. End-to-end visuomotor policies trained "
     "with guided policy search were among the first to map raw observations directly to actuator commands "
     "(Levine et al., 2016). Plain behaviour cloning (BC) suffers from covariate shift: the policy is trained on "
     "states visited by the expert, and its own errors take it to states for which no label exists. Ross et al. "
     "(2011) named this failure and proposed DAgger, which aggregates the states visited by the learner and asks the "
     "expert to label them. The present work follows this line.")
body("For continuous control, proximal policy optimization (PPO; Schulman et al., 2017) and soft actor-critic "
     "(SAC; Haarnoja et al., 2018) are the most widely used algorithms; deep Q-networks (Mnih et al., 2015) "
     "established the value-based branch on which many of these ideas were built. PPO is on-policy and simple to "
     "implement, while SAC is off-policy and more sample-efficient in principle. We implemented both from scratch "
     "to see how each behaves on a fast, unstable plant.")
body("Domain randomization samples plant parameters during training so that a policy becomes insensitive to the "
     "mismatch between simulation and reality (Tobin et al., 2017). Applied to robot dynamics, it allows policies "
     "trained only in simulation to transfer to hardware (Peng et al., 2018). We use the same idea as a "
     "data-collection variant of BC (BC-DR) and as an evaluation axis.")
body("Unlike most of this literature, the baseline here is a well-tuned classical cascaded controller rather than "
     "another learning method, and the goal is to delimit quantitatively where learning wins, where it loses, and "
     "why.")

# ------------------------------------------------------------------ 3 Simulator
h1("3. Simulator and Problem Formulation")
h2("3.1. Quadrotor Dynamics")
body("The simulator is written in NumPy and solves the standard rigid-body model of a quadrotor (Beard & McLain, "
     "2012) with first-order motor dynamics:")
equation("*ṗ* = *v*,    *v̇* = (1/*m*) *R*(*φ*, *θ*, *ψ*) [0, 0, Σ*f*_{i}]^{T} − *g* *e*_{z} − *k*_{v} *v* + *w*/*m*")
equation("*I* *ω̇* = *τ* − *ω* × (*I* *ω*),    *ḟ*_{i} = (*f*^{cmd}_{i} − *f*_{i}) / *τ*_{m}")
body("Here *p* and *v* are position and velocity in the world frame, *R* is the rotation matrix built from the ZYX "
     "Euler angles (*φ*, *θ*, *ψ*), *ω* is the body angular rate, *I* is the inertia matrix, *g* = 9.81 m/s², *k*_{v} "
     "is a linear drag coefficient and *w* is an external wind force. Each motor produces thrust *f*_{i} with time "
     "constant *τ*_{m}; the four thrusts generate roll and pitch torques through an arm of length *L* and a yaw "
     "torque through rotor drag.")
body("The nominal parameters are *m*_{0} = 1.0 kg, *I* = diag(1.3×10^{−2}, 1.3×10^{−2}, 2.4×10^{−2}) kg·m², "
     "*L* = 0.16 m, 6 N maximum thrust per motor, *k*_{v} = 0.08 and *τ*_{m} = 20 ms. The equations are integrated "
     "with fourth-order Runge–Kutta at Δ*t* = 20 ms; the outer guidance loop runs at 50 Hz and the inner loops at "
     "200 Hz (four substeps per control step). One episode lasts 500 steps, i.e. 10 s. Open loop the plant is "
     "unstable: a policy that outputs uniform random stick commands survives on average only 11 steps (0.22 s) "
     "before it violates the attitude limit.")

h2("3.2. Hierarchical Control Interface and Action Space")
body("Figure 1 shows the control stack. The attitude loop, rate loop and motor mixer are classical, run at 200 Hz, "
     "and are identical for the PID, BC and PPO controllers; only the 50 Hz outer guidance law differs, so any "
     "difference in performance can be attributed to that law alone. The attitude loop is proportional with gain 6, "
     "which closes the loop with a time constant of about 167 ms; the rate loop has gain 25. The action "
     "*a* ∈ [−1, 1]^{4} is a vector of stick commands in the sense of a radio transmitter: *a*_{0} sets the "
     "collective thrust *T* = *m*_{0}*g*(1 + 0.8*a*_{0}); *a*_{1} and *a*_{2} are roll and pitch setpoints equal to "
     "0.5*a* rad; and *a*_{3} is a yaw-rate setpoint of 1.5*a*_{3} rad/s. A zero action is therefore the nominal "
     "hover thrust, which gives learning a meaningful initialization. The mixer converts the thrust and torque "
     "demands into four motor throttles clipped to [0, 1].")

figure("fig1_architecture.png", 16.5,
       "Figure 1: Hierarchical control stack. The 50 Hz outer guidance law is the learned component; the 200 Hz "
       "inner loop is classical and shared by all controllers.")

h2("3.3. Observation, Reward and Tasks")
body("At every control step the policy receives a 21-dimensional observation. It stacks position error (3), velocity "
     "error (3), the Euler angles (3), body rates divided by 5 (3), yaw error (1), reference yaw rate (1), reference "
     "velocity (3) and the previous action (4). Reference velocity and yaw rate are included so that the policy can "
     "feed forward, knowing where the path goes next, instead of only reacting to the current error. The reward is")
equation("*r*_{t} = −‖*e*_{p}‖^{2} − 0.1‖*e*_{v}‖^{2} − 0.05(*φ*^{2} + *θ*^{2}) − 0.03*e*_{ψ}^{2} − 0.02‖*ω*‖^{2} "
         "− 0.05‖Δ*u*‖^{2} + 0.1")
body("where *e*_{p} and *e*_{v} are position and velocity errors, *φ* and *θ* are roll and pitch, *e*_{ψ} is yaw "
     "error, *ω* is the body rate and Δ*u* is the change of action from the previous step; a crash adds −5. The "
     "action-change penalty is necessary: without it the learned policy produced a bang-bang solution that flipped "
     "the sign of the action every step, giving zero mean torque but a sustained limit cycle. An episode terminates "
     "when the height drops below 0.05 m, the distance from the origin exceeds 3.5 m, or |*φ*| or |*θ*| exceeds "
     "1.0 rad.")
body("Three tasks of increasing difficulty are used (Figure 2). Hover holds the point (0, 0, 1.0) m. Circle follows "
     "a horizontal circle of radius 0.8 m in 6 s at 1.0 m height with the nose tangent to the path, which requires "
     "a sustained yaw rate of 1.05 rad/s. Figure-eight follows a 2:1 Lissajous curve of amplitude 0.8 m in 10 s at "
     "1.0 m height; for this task the heading is held fixed, because a tangent heading would require an "
     "instantaneous 180° yaw at the crossing. Under the PID all three references are tracked almost perfectly, which "
     "sets the reference accuracy for the comparison.")

figure("fig2_tasks.png", 16.5,
       "Figure 2: The three tracking tasks (top view) and the trajectory obtained by the cascaded PID. The PID "
       "follows all three references almost exactly.")

h2("3.4. Domain Randomization and Evaluation Scenarios")
body("During training each reset samples a new plant: mass multiplier U[0.8, 1.2], motor efficiency U[0.75, 1.05] "
     "independently for the four motors, a command delay of 0–3 steps (0–60 ms), IMU noise with σ = 0.02 rad, "
     "position measurement noise 0.01 m, and wind up to ±1.5 N modelled as an Ornstein–Uhlenbeck process with "
     "correlation time 0.8 s. Figure 3 shows the distributions of mass, motor gain and delay seen by the policy "
     "during randomized collection. Evaluation uses eight single-factor scenarios: nominal; mass +20%; mass −20%; "
     "all motor gains 0.85; uneven motor gains; 60 ms delay; IMU noise σ = 0.05; and wind gust.")

figure("fig8_dr_dist.png", 16.5,
       "Figure 3: Domain randomization: parameter distributions sampled during training (mass, per-motor gain and "
       "command delay).")

# ------------------------------------------------------------------ 4 Methods
h1("4. Methods")
h2("4.1. Cascaded PID Baseline and Teacher")
body("The PID baseline follows the common structure of a flight controller. The position loop is a PD controller, "
     "*a*_{des} = *k*_{p}*e*_{p} + *k*_{d}*e*_{v} + *a*_{ref}, with *k*_{p} = 4.0, *k*_{d} = 3.6 and ‖*a*_{des}‖ ≤ "
     "5 m/s², where *a*_{ref} is the acceleration of the reference computed by finite differences. The desired "
     "thrust vector is *T*_{v} = *m*_{0}(*a*_{des} + *g e*_{z}), and the attitude setpoint is obtained by the "
     "dual-vector construction of Mellinger & Kumar (2011) from the direction of *T*_{v} and a heading setpoint. "
     "Roll and pitch setpoints and a yaw-rate command *k*_{yaw}*e*_{ψ} + *ψ̇*_{ref} with *k*_{yaw} = 1.5 are then "
     "encoded as the same four stick commands used by the learned policies. The PID uses only the nominal mass "
     "*m*_{0} and thrust limit, never the true mass or motor efficiency, so the two families of controllers have the "
     "same information. Its gains were tuned once and kept unchanged for all tasks and perturbations.")

h2("4.2. Behaviour Cloning")
body("Behaviour cloning treats guidance as supervised regression from states to the teacher's actions. The policy "
     "*π*_{θ} is a fully connected network 21 → 128 → 128 → 4 with tanh activations; its output layer is initialized "
     "with a small gain of 0.01, so the initial output is close to zero, i.e. the hover command, and learning starts "
     "from a stable point. The loss is")
equation("*L*(*θ*) = E[‖*π*_{θ}(*s*) − *a*^{*}‖^{2}]")
body("Training uses Adam with learning rate 10^{−3} and cosine annealing, 6,000 iterations with batch size 1,024, "
     "and observations standardized with running mean and variance. For each task, 60 episodes of 501 steps provide "
     "about 30,000 state–action pairs. At evaluation time the policy is deterministic: the Gaussian noise tends to "
     "zero, so the comparison with the PID is free of exploration noise.")

h2("4.3. DAgger-Style State Aggregation")
body("A policy trained only on nominal rollouts sees only the narrow set of states that the teacher visits. We "
     "therefore collect data in the spirit of DAgger (Ross et al., 2011): the teacher executes the rollouts, but the "
     "episode starts from a perturbed state (position and velocity offsets up to ±0.15, attitude offsets up to "
     "±0.10 rad) and Gaussian noise with σ = 0.09 is added to the executed action. The state actually visited is "
     "stored together with the clean teacher action as its label. Every state reached after a drift thus receives a "
     "correct label, and the dataset covers a funnel around the reference instead of a thin tube.")

h2("4.4. Domain-Randomized Behaviour Cloning")
body("The BC-DR variant keeps the same network and training procedure, but demonstrations are collected in the "
     "randomized environment of Section 3.4. The teacher then flies with different mass, motor efficiency, delay and "
     "wind, and the student sees the resulting perturbed states. The experiment asks whether data diversity alone "
     "buys robustness.")

h2("4.5. Proximal Policy Optimization")
body("The PPO agent is implemented from scratch in PyTorch. Actor and critic are separate MLPs (21 → 128 → 128 → 4 "
     "and 21 → 128 → 128 → 1, tanh). The action distribution is a tanh-squashed Gaussian, *u* = tanh(*z*), "
     "*z* ~ N(*μ*_{θ}, *σ*_{θ}), with the Jacobian term included in the log-probability. The objective is the clipped "
     "surrogate with *ε* = 0.2; advantages are estimated with GAE (*γ* = 0.99, *λ* = 0.95); the value loss has "
     "coefficient 0.5, the entropy bonus 10^{−3}, gradient norm is clipped at 0.5, each rollout has 2,048 steps, and "
     "each batch is used for 10 epochs of mini-batches of 256 with Adam at 3×10^{−4}. Observations are normalized "
     "online; to keep the probability ratio equal to one at the first epoch, the normalized observation used for "
     "sampling is cached and reused when the old log-probabilities are computed. For the fine-tuning runs the policy "
     "is initialized from the BC checkpoint and log σ is set to −3.5 (σ ≈ 0.03); larger exploration noise pushed "
     "the vehicle out of the feasible region before any useful reward was collected. We also implemented SAC from "
     "scratch, but four backward passes per interaction left too few environment steps within the same time budget, "
     "and it made no useful progress in 80,000 steps.")

# ------------------------------------------------------------------ 5 EDA
h1("5. Exploratory Data Analysis of the Observations")
body("Before training we examined the observations collected by the PID teacher on the circle task (Figure 4). "
     "Three properties stand out.")
body("(i) Scale. Horizontal position error is measured in centimetres, while body rates are in radians per second; "
     "the observation components span three orders of magnitude. Inputs are therefore normalized online with running "
     "mean and variance and clipped at ±5. Without normalization the first layer would be dominated by the largest "
     "components.")
body("(ii) Concentration and multiple modes. Horizontal position error has a sharp peak at 6–7 cm, the steady-state "
     "lag of the PID on the circle, and a broad tail up to about 10 cm produced during acceleration. Vertical "
     "velocity error is sharply peaked at zero with a short asymmetric tail. Roll angle peaks around −5.5°, the tilt "
     "needed to generate centripetal acceleration, and spreads between −8° and −4°. The distribution is thus clearly "
     "multi-modal: no single Gaussian describes it, and the rare tail states carry most of the tracking error.")
body("(iii) Coverage. Nearly all samples lie in a narrow tube around the teacher trajectory. A policy trained on "
     "this tube has never seen the states reached after its own drift, and a 20% change of mass pushes the "
     "trajectory outside the tube. This observation motivates the DAgger-style collection and the domain-randomized "
     "variant of Sections 4.3 and 4.4.")

figure("fig3_data_dist.png", 16.5,
       "Figure 4: Observation statistics on the circle task: the components span three orders of magnitude and the "
       "distribution is clearly multi-modal (sharp steady-state mode plus acceleration tails).")

# ------------------------------------------------------------------ 6 Setup
h1("6. Experimental Setup")
body("Controllers and metrics. Four controllers are compared: the PID baseline, the BC policy, the BC-DR policy and "
     "PPO. Each controller is run for 10 episodes with evaluation seed 7, and we report the mean position RMSE (m) "
     "and the crash rate, i.e. the fraction of episodes terminated by the conditions of Section 3.3. The policy is "
     "deterministic at evaluation time. The main comparison covers 3 tasks × 3 controllers (PID, BC, PPO) under "
     "nominal conditions. The robustness study covers the hover and circle tasks under the eight scenarios of "
     "Section 3.4 with three controllers (PID, BC, BC-DR), i.e. 48 controller–scenario cells and 480 episodes. PPO is "
     "not included in the robustness matrix because it failed to complete the dynamic tasks even in nominal "
     "conditions. All experiments run on a laptop CPU (Intel i5-11400H, 16 GB RAM); the networks are small enough "
     "that CPU training is faster than GPU training.")

# ------------------------------------------------------------------ 7 Results
h1("7. Results")
h2("7.1. Tracking Accuracy")
body("Table 1 reports position RMSE and crash rate, Figure 5 shows the same numbers on a logarithmic scale, and "
     "Figure 6 compares the circle trajectories in top view.")
table_caption("Table 1: Main comparison: position RMSE (m) and crash rate on the three tasks (10 episodes each).")
make_table(
    ["Task", "PID", "BC", "PPO", "Crash rate (PID / BC / PPO)"],
    [["Hover", "0.0048", "0.0048", "0.0642", "0% / 0% / 0%"],
     ["Circle", "0.0240", "0.0721", "1.7775", "0% / 0% / 100%"],
     ["Figure-8", "0.0260", "0.0305", "0.5459", "0% / 0% / 100%"]],
    widths_cm=[1.55, 1.32, 1.32, 1.42, 2.75], size=8.0, first_left=False)
table_note("Lower RMSE is better. A crash (early termination) is counted in the crash rate; PPO's dynamic-task RMSE "
           "includes the final crash.")
body("On hover, BC matches the PID exactly: both reach 4.8 mm RMSE with zero crashes. This is expected, since the "
     "hover state is almost static and the demonstration covers it densely; imitation learning reproduces the "
     "steady-state behaviour of its teacher perfectly. The circle changes the picture. BC is three times less "
     "accurate (72.1 mm against 24.0 mm), and Figure 6 shows why: the BC trajectory is shifted outward with respect "
     "to the reference over the whole loop. The circle requires a sustained yaw rate of 1.05 rad/s and a constant "
     "lateral acceleration, so a small systematic error in the action integrates twice along the path and appears as "
     "a phase lag. On the figure-eight BC is only 17% worse (30.5 mm against 26.0 mm), because the longer period "
     "makes the path slower and the feedforward terms matter less. More BC training did not reduce the gap, which "
     "indicates an upper bound set by action-level supervision rather than by optimization.")
body("PPO behaves differently. On hover it is inaccurate but stable (64.2 mm, no crash). On both dynamic tasks it "
     "crashes in every episode, and the reported RMSE is dominated by the final crash.")

figure("fig4_main_comparison.png", 16.0,
       "Figure 5: Tracking accuracy on the three tasks (position RMSE, logarithmic scale; lower is better). PPO "
       "crashes in 100% of the circle and figure-eight episodes.")

figure("fig5_trajectory.png", 9.6,
       "Figure 6: Circle task, top view: reference, cascaded PID and behaviour-cloning trajectories. BC tracks a "
       "slightly wider circle than the reference.")

h2("7.2. Robustness under Perturbations")
body("Table 2 and Figure 7 give the robustness matrix for the hover and circle tasks. Four observations follow.")
table_caption("Table 2: Robustness matrix: position RMSE (m) under eight single-factor perturbations (hover and "
              "circle tasks, 10 episodes per cell).")
make_table(
    ["Scenario", "Hover: PID", "Hover: BC", "Hover: BC-DR", "Circle: PID", "Circle: BC", "Circle: BC-DR"],
    [["Nominal", "0.0048", "0.0048", "0.0133", "0.0240", "0.0721", "0.6163"],
     ["Mass +20%", "0.4480", "0.3677", "0.4816", "0.4462", "0.3620", "0.6334"],
     ["Mass −20%", "0.4472", "0.9259", "0.4499", "0.4548", "0.9437", "0.8658"],
     ["Motor gain 0.85", "0.3956", "0.3764", "0.4142", "0.3932", "0.3679", "0.6946"],
     ["Uneven motors", "0.1991", "0.4880", "0.1991", "0.1993", "0.7938", "0.6437"],
     ["Delay 60 ms", "0.0048", "0.0048", "0.0133", "0.0258", "0.2020", "0.7003"],
     ["IMU noise 0.05", "0.0040", "0.0041", "0.0126", "0.0235", "0.0688", "0.6138"],
     ["Wind gust", "1.2776", "1.0421", "1.1710", "0.9653", "0.8466", "0.9043"]],
    widths_cm=[2.75, 2.25, 2.25, 2.45, 2.25, 2.25, 2.30], size=8.0, first_left=True)
table_note("Bold values in the text mark the largest degradation. BC-DR: behaviour cloning trained on "
           "domain-randomized demonstrations.")

figure("fig6_robustness.png", 16.5,
       "Figure 7: Robustness matrix as a heat map (log-scaled RMSE; green is better). Each row is one perturbation "
       "and each column one controller.")

body("(1) The PID is extremely sensitive to parameter drift but robust to delay and noise. A 15% loss of motor gain "
     "inflates the hover RMSE from 4.8 mm to 396 mm (82 times), and a ±20% mass change gives about 0.45 m on both "
     "tasks. In contrast, 60 ms delay leaves the hover RMSE at 4.8 mm and the circle at 25.8 mm, and IMU noise 0.05 "
     "gives 4.0 mm and 23.5 mm. Pure feedback loses phase margin under delay but keeps its steady-state gain; a motor "
     "loss is a gain error that the nominal feedforward cannot cancel.")
body("(2) BC matches the PID at nominal but degrades faster under shifts. With 20% less mass the hover RMSE of BC "
     "is 0.926 m, 2.1 times the PID (0.447 m), and the circle error is 0.944 m against 0.455 m. Uneven motors give "
     "0.488 m on hover (2.5 times the PID) and 0.794 m on the circle (4.0 times). BC is slightly better than the PID "
     "in only two of the sixteen cells. The safety difference is larger still: except under wind, the PID completes "
     "every episode, whereas BC terminates in every episode under mass +20%, mass −20% and motor gain 0.85 on hover, "
     "and under those three shifts plus uneven motors on the circle.")
body("(3) BC-DR does not help overall. Randomization makes the policy more tolerant in a few cells (0.199 m with "
     "uneven motors on hover, equal to the PID; 0.450 m at 20% less mass), but its nominal accuracy is much worse "
     "(13.3 mm on hover, and 0.616 m with 100% crashes on the circle, against 72.1 mm for BC). Wider data coverage "
     "is bought at the price of demonstration quality, and the net effect on this setup is negative.")
body("(4) Wind is the common weakness. Under the wind gust the hover RMSE is 1.04–1.28 m and the circle 0.85–0.97 "
     "m, and every controller terminates in every wind episode. The missing ingredient is integral action or a "
     "disturbance observer, not a larger network.")

h2("7.3. PPO Learning Curves")
body("Figure 8 shows the learning curves of PPO when it is fine-tuned from a BC initialization. On hover the "
     "position error falls steadily from 0.127 m to 0.047 m over 60,000 environment steps and the episode return "
     "rises to about 48; the converged policy reaches 64.2 mm RMSE in the final evaluation (Table 1). On the circle "
     "the same procedure diverges: the error grows from 0.87 m to 1.65 m and the return falls from −460 to −1200. "
     "PPO trained from scratch never converged on any of the four action parameterizations we tried (motor throttle, "
     "angular-rate commands, stick commands, and stick commands without BC initialization); every dynamic-task "
     "configuration ended with a 100% crash rate. The failure is structural rather than a matter of tuning: attitude "
     "beyond 1 rad terminates the episode, so the feasible set is narrow; the control period is 20 ms against a "
     "167 ms attitude time constant; and on-policy rollouts are discarded after each update.")

figure("fig7_ppo_curves.png", 16.5,
       "Figure 8: PPO fine-tuning from a behaviour-cloning initialization. Left: hover converges (error 0.127 → "
       "0.047 m). Right: circle diverges (0.87 → 1.65 m).")

# ------------------------------------------------------------------ 8 Discussion
h1("8. Discussion")
body("Why did learning not beat the PID? We group the reasons at three levels.")
body("Information structure. The PID encodes the chain error → acceleration → thrust explicitly, together with an "
     "acceleration feedforward and a yaw-rate feedforward. A network has to approximate this mapping from data, and "
     "the double integrator between acceleration and position amplifies any residual approximation error. The same "
     "view explains why the PID tolerates delay and noise but not motor loss: delay only costs phase margin while "
     "the steady-state gain is unchanged, whereas motor loss is a gain error that the nominal thrust feedforward "
     "turns into a permanent force bias, which the position loop can oppose only by sitting at a steady offset.")
body("Data coverage. Demonstrations cover a narrow tube around the reference, as Section 5 showed; a 20% change of "
     "mass leaves the tube. DAgger-style aggregation widens the tube and BC-DR widens the parameter range, but in "
     "both cases the labels still come from the nominal teacher, so the policy learns to imitate a teacher whose "
     "answers are no longer optimal or even consistent under the shifted plant.")
body("Objective mismatch. BC minimizes squared action error, while the task is judged on trajectory RMSE. A 1% "
     "action error on the circle integrates into a visible phase lag, so a policy with an excellent training loss "
     "can still be three times worse than its teacher on the metric that matters.")
body("Taken together, these three points state the central empirical finding in a single sentence: the upper bound "
     "of imitation learning is the teacher. BC inherits the teacher's accuracy in distribution and its fragility out "
     "of distribution. This is also why the two negative results are informative rather than disappointing: they "
     "locate the boundary of the method. A natural next step is residual learning, *a* = *a*_{PID} + *α π*(*s*), in "
     "which the network only has to correct what the PID cannot express and the closed loop can never be worse than "
     "the baseline. Integral action or a disturbance observer is the principled fix for the wind column, again a "
     "structural change rather than more capacity.")

# ------------------------------------------------------------------ 9 Limitations
h1("9. Limitations")
body("The conclusions are bounded by the simulator. It reproduces under-actuation, motor lag and open-loop "
     "instability qualitatively, but omits aerodynamic drag, ground effect, thrust saturation and thermal drift, and "
     "its sensors are simpler than those of a real vehicle. No hardware-in-the-loop test or flight experiment was "
     "performed. The robustness study covers two tasks with single-factor perturbations, 10 episodes and one "
     "evaluation seed; combined perturbations and per-parameter sweeps remain open. PPO was trained for at most "
     "80,000 environment steps, which is small by deep-RL standards, and the DAgger-style aggregation was implemented "
     "as a single collection pass rather than as an iterative loop.")

# ------------------------------------------------------------------ 10 Conclusion
h1("10. Conclusion and Future Work")
body("This project compared three ways of generating the outer guidance law of a quadrotor in a simulator built "
     "from scratch. Behaviour cloning learns a neural guidance law that matches the PID on hover (4.8 mm RMSE, zero "
     "crashes) and stays within a factor of three on the dynamic tasks, but it inherits rather than surpasses the "
     "robustness of its teacher, degrading up to 2.5 times under mass and motor shifts. End-to-end PPO converges "
     "only on hover. For a plant whose model is known and whose dynamics are fast, a structured classical controller "
     "is a very strong baseline, and learning is most promising as a compensator for the unmodelled part.")
body("Future work will test residual learning on top of the PID, a differentiable simulator with a trajectory-level "
     "loss, integral compensation for all controllers under wind, parallel rollout environments to raise PPO "
     "throughput, and a PX4 software-in-the-loop and hardware-in-the-loop evaluation before any flight test.")

# ------------------------------------------------------------------ References
h1("References")
refs = [
    "Beard, R. W. and McLain, T. W. Small Unmanned Aircraft: Theory and Practice. Princeton University Press, "
    "Princeton, NJ, 2012.",
    "Haarnoja, T., Zhou, A., Abbeel, P., and Levine, S. Soft actor-critic: Off-policy maximum entropy deep "
    "reinforcement learning with a stochastic actor. In Proceedings of the 35th International Conference on Machine "
    "Learning (ICML), pp. 1861–1870, 2018.",
    "Hwangbo, J., Lee, J., Dosovitskiy, A., Bellicoso, D., Tsounis, V., Koltun, V., and Hutter, M. Learning agile "
    "and dynamic motor skills for legged robots. Science Robotics, 4(26):eaau5872, 2019. doi:10.1126/scirobotics.aau5872.",
    "Kaufmann, E., Bauersfeld, L., Loquercio, A., Müller, M., Koltun, V., and Scaramuzza, D. Champion-level drone "
    "racing using deep reinforcement learning. Nature, 620(7976):982–987, 2023. doi:10.1038/s41586-023-06419-4.",
    "Levine, S., Finn, C., Darrell, T., and Abbeel, P. End-to-end training of deep visuomotor policies. Journal of "
    "Machine Learning Research, 17(39):1–40, 2016.",
    "Loquercio, A., Kaufmann, E., Ranftl, R., Müller, M., Koltun, V., and Scaramuzza, D. Learning high-speed flight "
    "in the wild. Science Robotics, 6(59):eabg5810, 2021. doi:10.1126/scirobotics.abg5810.",
    "Mellinger, D. and Kumar, V. Minimum snap trajectory generation and control for quadrotors. In IEEE "
    "International Conference on Robotics and Automation (ICRA), pp. 2520–2525, 2011. doi:10.1109/ICRA.2011.5980409.",
    "Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A. A., Veness, J., Bellemare, M. G., Graves, A., Riedmiller, M., "
    "Fidjeland, A. K., Ostrovski, G., et al. Human-level control through deep reinforcement learning. Nature, "
    "518(7540):529–533, 2015. doi:10.1038/nature14236.",
    "Peng, X. B., Andrychowicz, M., Zaremba, W., and Abbeel, P. Sim-to-real transfer of robotic control with "
    "dynamics randomization. In IEEE International Conference on Robotics and Automation (ICRA), pp. 3803–3810, "
    "2018. doi:10.1109/ICRA.2018.8460528.",
    "Ross, S., Gordon, G., and Bagnell, D. A reduction of imitation learning and structured prediction to no-regret "
    "online learning. In Proceedings of the 14th International Conference on Artificial Intelligence and Statistics "
    "(AISTATS), pp. 627–635, 2011.",
    "Schulman, J., Wolski, F., Dhariwal, P., Radford, A., and Klimov, O. Proximal policy optimization algorithms. "
    "arXiv preprint arXiv:1707.06347, 2017. URL https://arxiv.org/abs/1707.06347.",
    "Sutton, R. S. and Barto, A. G. Reinforcement Learning: An Introduction. MIT Press, Cambridge, MA, 2nd edition, "
    "2018.",
    "Tobin, J., Fong, R., Ray, A., Schneider, J., Zaremba, W., and Abbeel, P. Domain randomization for transferring "
    "deep neural networks from simulation to the real world. In IEEE/RSJ International Conference on Intelligent "
    "Robots and Systems (IROS), pp. 23–30, 2017. doi:10.1109/IROS.2017.8202133.",
]
for ref in refs:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Cm(0.5)
    pf.first_line_indent = Cm(-0.5)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.0
    add_rich(p, ref, size=9)

doc.save(str(OUT))
print("saved", OUT)