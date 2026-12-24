# -*- coding: utf-8 -*-
"""
ppt_gen_en.py —— English 12-slide deck (5-minute talk) with speaker notes.

Layout helpers are reused from ppt_gen.py; figures come from results/figures_en.
Every slide carries the full spoken script in its PowerPoint notes, so the deck
can be presented from Presenter View without memorising anything.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace") if hasattr(sys.stdout, "reconfigure") else None

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches

from ppt_gen import (ACCENT, DARK, FONT, GRAY, GREEN, LIGHT, ORANGE, PRIMARY,
                     ROOT, SW, SH, WHITE, add_table, box, bullets, cover_logo,
                     footer, formula, get, new, pic, title_bar, txt, txtmid)

FIG = ROOT / "results" / "figures_en"
MET = ROOT / "results" / "metrics"
OUT = ROOT / "Quadrotor_Tracking_5min_EN.pptx"


def note(slide, seconds, script):
    """Attach the spoken script to the slide notes."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = f"[ about {seconds} s ]\n\n" + script.strip()


# ======================================================================
def build_en():
    prs = Presentation()
    prs.slide_width, prs.slide_height = SW, SH
    pg = 0

    mp = MET / "main_results.csv"
    main_df = pd.read_csv(mp) if mp.exists() else None

    # ------------------------------------------------ 1 Cover
    s = new(prs); pg += 1
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    bg.fill.solid(); bg.fill.fore_color.rgb = PRIMARY
    bg.line.fill.background(); bg.shadow.inherit = False
    cover_logo(s, badge=True)
    bd = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(4.42), SW, Inches(0.055))
    bd.fill.solid(); bd.fill.fore_color.rgb = ACCENT
    bd.line.fill.background(); bd.shadow.inherit = False
    txt(s, Inches(0.8), Inches(2.7), Inches(11.7), Inches(1.55),
        "Learning-Based Trajectory Tracking\nControl for a Quadrotor",
        size=31, bold=True, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.35)
    txt(s, Inches(0.8), Inches(4.62), Inches(11.7), Inches(0.9),
        "A self-built 6-DoF simulator · behavior cloning with DAgger · PPO as a control "
        "· domain-randomized robustness study",
        size=13, color=RGBColor_COMPAT(), align=PP_ALIGN.CENTER)
    txt(s, Inches(0.8), Inches(5.42), Inches(11.7), Inches(1.3),
        "Machine Learning Course Project\nWang Liangchen  |  Control Engineering  |  December 2026",
        size=14, color=WHITE, align=PP_ALIGN.CENTER, spacing=1.55)
    note(s, 15, """
Good morning everyone. I'm Wang Liangchen, from Control Engineering.
My course project: Learning-Based Trajectory Tracking Control for a Quadrotor -
a self-built 6-DoF simulator, behavior cloning with DAgger, PPO as a control, and a domain-randomized robustness study.
""")

    # ------------------------------------------------ 2 Motivation
    s = new(prs); pg += 1
    title_bar(s, "Motivation: Why This Problem Is Worth Doing", "Background & Research Question")
    bullets(s, Inches(0.55), Inches(1.12), Inches(7.5), [
        ("Real engineering value",
         "delivery, inspection and search-and-rescue drones must track a reference path accurately - and keep tracking it when the payload or a motor changes"),
        ("Learning is entering flight control",
         "neural policies promise to replace hand-tuned guidance laws; whether they deliver, and when, is an open practical question"),
        ("Deployment gap",
         "real autopilots keep their fast inner loop; a learned policy has to fit on top of it as stick commands, not replace it"),
        ("What the field is missing",
         "most studies report one task and one condition; a practitioner needs a map of where learning wins, where it loses, and why"),
    ], size=11, gap=8)
    box(s, Inches(8.35), Inches(1.12), Inches(4.45), Inches(1.75),
        "Research question\n\nCan a learned controller match or beat\na tuned PID, and is it more robust\nunder parameter drift?",
        PRIMARY, size=12, bold=False)
    box(s, Inches(8.35), Inches(3.12), Inches(4.45), Inches(2.2),
        "Our answer\n\n(1) Hover: matched  (4.8 mm)\n(2) Dynamic tasks: within 3x\n"
        "(3) Robustness: did not beat the teacher\n(4) End-to-end PPO: did not converge",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11, bold=False)
    txt(s, Inches(0.55), Inches(4.55), Inches(7.5), Inches(1.35),
        "What this project delivers:\n"
        "- a deployable interface: the learned policy outputs PX4 stick commands\n"
        "- a quantitative accuracy / robustness map, not a single demo\n"
        "- a clear boundary: when to keep a PID, and when learning is worth the effort",
        size=10.5, color=GRAY, spacing=1.45)
    box(s, Inches(0.5), Inches(6.0), Inches(12.33), Inches(0.6),
        "Why it matters: a learned controller that stays accurate under payload and motor drift would cut tuning time on every new airframe.",
        LIGHT, text_color=PRIMARY, size=12)
    note(s, 45, """
First, why this problem is worth doing.
Real engineering value: delivery, inspection and search-and-rescue drones must track a reference path accurately - and keep tracking it when the payload or a motor changes.
Learning is entering flight control: neural policies promise to replace hand-tuned guidance laws; whether they deliver, and when, is an open practical question.
Deployment gap: real autopilots keep their fast inner loop; a learned policy has to fit on top of it as stick commands, not replace it.
What the field is missing: most studies report one task and one condition; a practitioner needs a map of where learning wins, where it loses, and why.
So the research question: can a learned controller match or beat a tuned PID, and is it more robust under parameter drift?
Our short answer: hover, matched, 4.8 millimetres; dynamic tasks, within three times; robustness, did not beat the teacher; end-to-end PPO, did not converge.
Why it matters: a learned controller that stays accurate under payload and motor drift would cut tuning time on every new airframe.
""")

    # ------------------------------------------------ 3 Positioning
    s = new(prs); pg += 1
    title_bar(s, "Positioning: What Makes This Project Different",
              "Compared with a typical course project")
    rows = [["Dimension", "Typical project", "This project"],
            ["Data", "Gym / MuJoCo environment or a ready dataset",
             "Self-written 6-DoF simulator; all physics and the inner loop"],
            ["Interface", "Motor throttles handed to the policy\n(not possible on a real drone)",
             "Stick commands, same semantics as PX4 RC input"],
            ["Algorithms", "stable-baselines3, a single import",
             "BC, DAgger and PPO implemented from scratch in PyTorch"],
            ["Evaluation", "One learning curve, one condition",
             "3 tasks x 3 controllers x 8 perturbations = 96 runs"],
            ["Conclusion", "\"My method is better\"",
             "Report PPO's failure and explain the mechanism"]]
    add_table(s, Inches(0.55), Inches(1.12), Inches(12.25), rows,
              widths=[Inches(1.5), Inches(4.9), Inches(5.85)],
              size=10, head=11, row_h=0.66)
    box(s, Inches(0.55), Inches(5.1), Inches(6.0), Inches(0.8),
        "About 2,000 lines of Python; environment, algorithms, training,\nevaluation and plots are all reproducible",
        LIGHT, text_color=PRIMARY, size=11)
    box(s, Inches(6.75), Inches(5.1), Inches(6.05), Inches(0.8),
        "New task: change one reference function. New airframe:\nchange physical parameters. The algorithms stay untouched",
        LIGHT, text_color=PRIMARY, size=11)
    txt(s, Inches(0.55), Inches(6.15), Inches(12.25), Inches(0.6),
        "The difference is not which algorithm I used, but whether the interface is deployable, "
        "the evaluation is systematic, and the conclusion is honest.",
        size=11, color=GRAY)
    note(s, 35, """
What makes this project different from a typical course project?
Data: not a Gym or MuJoCo environment, but a self-written 6-DoF simulator - all physics and the inner loop.
Interface: not motor throttles, but stick commands, same semantics as PX4 RC input.
Algorithms: not stable-baselines3, but BC, DAgger and PPO implemented from scratch in PyTorch.
Evaluation: not one learning curve, but three tasks, three controllers, eight perturbations - 96 runs.
Conclusion: not "my method is better", but report PPO's failure and explain the mechanism.
The difference is not which algorithm I used, but whether the interface is deployable, the evaluation is systematic, and the conclusion is honest.
""")

    # ------------------------------------------------ 4 MDP
    s = new(prs); pg += 1
    title_bar(s, "Problem Formulation: A Markov Decision Process", "Problem Formulation")
    formula(s, Inches(0.55), Inches(1.08), Inches(12.25), Inches(0.5),
            "MDP = < S, A, P, r, gamma >   ;   find pi*(a|s) maximising  J(pi) = E[ sum gamma^t r(s_t, a_t) ]",
            size=12.5)
    rows = [["Element", "Definition", "Size"],
            ["State s", "position error 3 + velocity error 3 + Euler angles 3 + body rate/5 of 3\n"
                       "+ yaw error 1 + reference yaw rate 1 + reference velocity 3 + previous action 4",
             "21-D"],
            ["Action a", "collective thrust / roll setpoint / pitch setpoint / yaw-rate setpoint", "[-1,1]^4"],
            ["Reward r", "-|e_p|^2 -0.1|e_v|^2 -0.05(phi^2+theta^2) -0.03 e_psi^2 -0.02|w|^2 -0.05|du|^2 +0.1; crash -5",
             "scalar"],
            ["Termination", "height < 0.05 m / position > 3.5 m / |phi| or |theta| > 1.0 rad", "crash"]]
    add_table(s, Inches(0.55), Inches(1.78), Inches(12.25), rows,
              widths=[Inches(1.35), Inches(9.15), Inches(1.75)],
              size=10, head=11, row_h=0.62)
    bullets(s, Inches(0.55), Inches(4.95), Inches(12.25), [
        ("Why v_ref and yaw-rate_ref are in the state",
         "so the policy can feed forward - it knows where the path goes next, instead of only reacting to error"),
        ("Why the action is stick commands, not throttle",
         "the 200 Hz inner loop stays classical; only the outer guidance law is learned"),
        ("Why the |du|^2 penalty is necessary",
         "without it the policy learns a step-to-step sign-flipping bang-bang solution: zero mean torque, but a sustained limit cycle"),
    ], size=10.5, gap=5)
    note(s, 30, """
Problem formulation: a Markov decision process.
State: 21 dimensions - position error, velocity error, Euler angles, body rate, yaw error, reference yaw rate, reference velocity, and previous action.
Action: collective thrust, roll setpoint, pitch setpoint, yaw-rate setpoint.
Reward: dominated by position error, with small penalties on velocity, attitude and action changes; a crash costs minus five.
Why v_ref and yaw-rate_ref? So the policy can feed forward.
Why stick commands, not throttle? The 200 Hz inner loop stays classical; only the outer guidance law is learned.
""")

    # ------------------------------------------------ 5 Data I
    s = new(prs); pg += 1
    title_bar(s, "Data I: The Simulator and the Control Stack", "Data - Simulator")
    pic(s, FIG / "fig1_architecture.png", Inches(0.3), Inches(1.0), Inches(7.5), Inches(3.95))
    bullets(s, Inches(7.95), Inches(1.05), Inches(4.9), [
        ("Rigid-body dynamics", "p_dot = v; v_dot = R[0,0,sum f]/m - g e_z - k_v v; I w_dot = tau - w x (Iw)"),
        ("First-order motor lag", "tau_m = 20 ms, matching real motor response"),
        ("RK4 integration", "dt = 20 ms, stable over 500-step episodes"),
        ("No external dataset", "each episode samples 501 tuples (s, a, r, s')"),
        ("Physical parameters", "m = 1.0 kg, I = diag(1.3e-2, 1.3e-2, 2.4e-2), arm 0.16 m, 6 N per motor"),
    ], size=10, gap=5)
    box(s, Inches(0.5), Inches(5.15), Inches(12.33), Inches(0.6),
        "Why the hierarchy matters: the 200 Hz inner loop is shared by PID and the learned policy, so any gap is attributable to the guidance law alone",
        LIGHT, text_color=PRIMARY, size=11)
    box(s, Inches(0.5), Inches(5.95), Inches(12.33), Inches(0.6),
        "Evidence that the problem is genuinely hard: a random policy survives only 11 steps (0.22 s) before losing attitude control",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=11)
    note(s, 35, """
Data one: the simulator and the control stack.
Rigid-body dynamics, first-order motor lag of 20 milliseconds, RK4 integration at 20 milliseconds, no external dataset - each episode samples 501 tuples.
Physical parameters: mass 1 kilogram, arm 0.16 metres, 6 newtons per motor.
Why the hierarchy matters: the 200 Hz inner loop is shared by PID and the learned policy, so any gap is attributable to the guidance law alone.
And the problem is genuinely hard: a random policy survives only 11 steps - 0.22 seconds - before losing attitude control.
""")

    # ------------------------------------------------ 6 Data II
    s = new(prs); pg += 1
    title_bar(s, "Data II: Tasks, Observations and Randomization", "Data - Tasks & Distributions")
    pic(s, FIG / "fig2_tasks.png", Inches(0.3), Inches(0.98), Inches(8.0), Inches(3.55))
    bullets(s, Inches(8.45), Inches(1.0), Inches(4.4), [
        ("Hover", "hold a point; steady-state accuracy; easy"),
        ("Circle", "R = 0.8 m, T = 6 s, needs a sustained 1.05 rad/s yaw; medium"),
        ("Figure-8", "Lissajous 2:1, T = 10 s, curvature reverses at the crossing; hard"),
        ("Protocol", "10 episodes x 501 steps; report RMSE and crash rate"),
    ], size=10, gap=5)
    cards = [
        ("21-D state", "errors, attitude, rates,\nfeedforward, last action"),
        ("3 orders of magnitude", "position error in cm,\nbody rate in rad/s"),
        ("Clearly multi-modal", "steady-state mode\nplus a wide acceleration tail"),
        ("5 perturbation families", "mass, motors, delay,\nnoise, wind"),
    ]
    x = Inches(0.5)
    for head, body in cards:
        box(s, x, Inches(4.32), Inches(2.92), Inches(1.5), f"{head}\n{body}",
            LIGHT, text_color=PRIMARY, size=10, bold=False)
        x += Inches(3.08)
    txt(s, Inches(0.5), Inches(6.05), Inches(12.35), Inches(0.55),
        "The scale gap forces online normalisation; the multi-modal spread explains why demonstrations that only "
        "cover the tube around the reference generalise poorly.",
        size=11, color=GRAY)
    note(s, 30, """
Data two: tasks, observations, randomization.
Three tasks, easy to hard: hover, hold a point; circle, radius 0.8 metres, period 6 seconds, a sustained yaw of 1.05 radians per second; figure-eight, Lissajous 2 to 1, period 10 seconds, curvature reverses at the crossing.
Protocol: 10 episodes times 501 steps, report RMSE and crash rate.
Two data properties: the observations span three orders of magnitude, which forces online normalisation; and the distribution is clearly multi-modal, which explains why demonstrations that only cover the tube around the reference generalise poorly.
""")

    # ------------------------------------------------ 7 Methods overview
    s = new(prs); pg += 1
    title_bar(s, "Methods: Three Routes", "Three Approaches")
    y = Inches(1.1)
    box(s, Inches(0.55), y, Inches(3.9), Inches(0.7), "1  Cascaded PID  (baseline / teacher)",
        LIGHT, text_color=PRIMARY, line=PRIMARY, size=12)
    box(s, Inches(4.75), y, Inches(3.9), Inches(0.7), "2  Behavior cloning + DAgger  (main)",
        PRIMARY, size=12)
    box(s, Inches(8.95), y, Inches(3.83), Inches(0.7), "3  PPO  (control)",
        ORANGE, size=12)
    rows = [["", "1  Cascaded PID", "2  Behavior cloning", "3  PPO"],
            ["Signal", "none (hand-tuned gains)", "demonstrated actions from the PID", "scalar reward"],
            ["Data", "0", "about 30k (s, a) pairs", "hundreds of thousands of steps"],
            ["Objective", "-", "min |pi(s) - a_teacher|^2", "max E[sum gamma^t r]"],
            ["Strength", "very accurate, interpretable", "one supervised run, reproduces reliably", "can in principle exceed the teacher"],
            ["Risk", "fails as soon as parameters drift", "covariate shift; upper bound = teacher", "exploration noise can crash it"]]
    add_table(s, Inches(0.55), Inches(2.0), Inches(12.25), rows,
              widths=[Inches(1.35), Inches(3.5), Inches(3.5), Inches(3.9)],
              size=9.5, head=10.5, row_h=0.5)
    box(s, Inches(0.55), Inches(5.5), Inches(12.25), Inches(0.6),
        "Route taken: build a trustworthy PID baseline, then use it as a teacher for imitation learning, "
        "then try end-to-end PPO, then compare robustness",
        LIGHT, text_color=PRIMARY, size=11)
    txt(s, Inches(0.55), Inches(6.3), Inches(12.25), Inches(0.6),
        "Fairness note: the PID also only knows nominal parameters (m0 = 1 kg, f_max = 6 N). It never sees the true mass "
        "or motor efficiency, so both families have exactly the same information.",
        size=10.5, color=GRAY)
    note(s, 30, """
Methods: three routes.
One, cascaded PID - baseline, and later teacher.
Two, behavior cloning plus DAgger - main method.
Three, PPO - control.
Route taken: build a trustworthy PID baseline, then use it as a teacher for imitation learning, then try end-to-end PPO, then compare robustness.
Fairness note: the PID also only knows nominal parameters - mass 1 kilogram, 6 newtons per motor. It never sees the true mass or motor efficiency, so both families have exactly the same information.
""")

    # ------------------------------------------------ 8 BC
    s = new(prs); pg += 1
    title_bar(s, "Main Method: Behavior Cloning with DAgger", "Main Method")
    formula(s, Inches(0.55), Inches(1.08), Inches(7.4), Inches(0.6),
            "L(theta) = E_(s,a*) [ |pi_theta(s) - a*|^2 ]    ,    pi: 21 -> 128 -> 128 -> 4 (ReLU)", size=11.5)
    box(s, Inches(8.3), Inches(1.08), Inches(4.5), Inches(0.6),
        "6,000 iterations / batch 1,024 / about 2 min per task", LIGHT,
        text_color=PRIMARY, size=10.5, bold=False)
    bullets(s, Inches(0.55), Inches(1.95), Inches(6.05), [
        ("Why an MLP", "the task is Markov once the state contains the feedforward terms, so no memory is needed"),
        ("Output gain 0.01", "the initial output is about zero, which is the hover command - learning starts from a stable point"),
        ("Deterministic evaluation", "sigma tends to zero, so exploration noise is removed and the comparison with PID is fair"),
    ], size=11, gap=9)
    bullets(s, Inches(6.75), Inches(1.95), Inches(6.05), [
        ("The fatal flaw of plain BC", "covariate shift: data only covers the teacher's tube, so once the policy drifts, "
                                  "it sees states it was never trained on"),
        ("The DAgger fix", "collect with initial offsets of +/-0.15 m and action noise 0.09, so recovery states also get correct labels"),
        ("Three rounds", "roll out the current policy, label with the PID, merge into the dataset, retrain"),
    ], size=11, gap=9)
    box(s, Inches(0.55), Inches(4.05), Inches(12.25), Inches(0.6),
        "The upper bound of BC is the teacher: supervised learning minimises the deviation from the teacher's action, "
        "so it cannot exceed the teacher's optimality. The robustness results confirm this exactly.",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=10.5)
    box(s, Inches(0.55), Inches(4.85), Inches(12.25), Inches(0.55),
        "BC-DR variant: same pipeline, but demonstrations are collected with full domain randomization "
        "(mass, motors, delay, noise, wind) - does data diversity buy robustness?",
        LIGHT, text_color=PRIMARY, size=10.5)
    txt(s, Inches(0.55), Inches(5.7), Inches(12.25), Inches(1.2),
        "Why not SAC: a from-scratch SAC agent was tried, but it needs four backward passes per interaction "
        "and made no useful progress within 80k steps, so the effort went to BC and PPO instead.\n\n"
        "Where the engineering time went: about half of the project. The observation-normalisation statistics had to be "
        "cached at sampling time, the reset had to start on the reference, and a wind disturbance that ignored its own "
        "on/off switch was inflating the PID error by a factor of ten.",
        size=10, color=GRAY, spacing=1.5)
    note(s, 40, """
Main method: behavior cloning with DAgger.
A small MLP maps the 21-D state to four actions - 21 to 128 to 128 to 4 - trained by regression on the teacher's actions.
Why an MLP? The task is Markov once the state contains the feedforward terms.
The fatal flaw of plain BC is covariate shift: data only covers the teacher's tube.
The DAgger fix: initial offsets of plus-minus 0.15 metres and action noise 0.09, so recovery states also get correct labels.
Three rounds: roll out the current policy, label with the PID, merge into the dataset, retrain.
And the upper bound of BC is the teacher - it cannot exceed the teacher's optimality. The robustness results confirm this exactly.
So BC-DR asks: does data diversity buy robustness?
""")

    # ------------------------------------------------ 9 Results I
    s = new(prs); pg += 1
    title_bar(s, "Results I: Tracking Accuracy", "Results - Main Comparison")
    pic(s, FIG / "fig4_main_comparison.png", Inches(0.25), Inches(0.98), Inches(7.7), Inches(3.75))
    rows = [["Task", "PID", "BC", "PPO"]]
    for task, cn in [("hover", "Hover"), ("circle", "Circle"), ("eight", "Figure-8")]:
        r = [cn]
        for algo in ["PID", "BC", "PPO"]:
            v = get(main_df, task, algo)
            r.append("-" if v is None else f"{v:.4f}")
        rows.append(r)
    add_table(s, Inches(8.2), Inches(1.1), Inches(4.65), rows,
              widths=[Inches(1.1), Inches(1.18), Inches(1.18), Inches(1.19)],
              size=9.5, head=10, row_h=0.34, hl_rows=(2, 3))
    txt(s, Inches(8.2), Inches(2.72), Inches(4.65), Inches(0.3),
        "Position RMSE (m), lower is better", size=9, color=GRAY)
    box(s, Inches(8.2), Inches(3.05), Inches(4.65), Inches(1.3),
        "Crash rate\nPID   0% / 0% / 0%\nBC    0% / 0% / 0%\nPPO   0% / 100% / 100%",
        LIGHT, text_color=PRIMARY, size=10, bold=False)
    bullets(s, Inches(0.4), Inches(4.9), Inches(12.45), [
        ("Hover: exact match", "4.8 mm, identical to PID - imitation learning reproduces steady-state behaviour perfectly"),
        ("Circle: 3x worse", "72 mm vs 24 mm; the task needs sustained yaw and lateral acceleration, so a small action error integrates into phase lag"),
        ("Figure-8: only 17% worse", "longer period (10 s) means lower speed, so feedforward accuracy matters less"),
    ], size=10.5, gap=5)
    note(s, 35, """
Results one: tracking accuracy. Position RMSE, lower is better.
Hover: exact match - 4.8 millimetres, identical to PID.
Circle: three times worse - 72 millimetres against 24 - the task needs sustained yaw and lateral acceleration, so a small action error integrates into phase lag.
Figure-eight: only 17 percent worse - the longer period means lower speed, so feedforward accuracy matters less.
Crash rate: PID zero, zero, zero; BC zero, zero, zero; PPO zero on hover, 100 percent on both dynamic tasks.
""")

    # ------------------------------------------------ 10 Results II
    s = new(prs); pg += 1
    title_bar(s, "Results II: Robustness Matrix", "Results - Robustness")
    pic(s, FIG / "fig6_robustness.png", Inches(0.25), Inches(0.98), Inches(12.8), Inches(3.75))
    bullets(s, Inches(0.4), Inches(4.85), Inches(12.45), [
        ("PID is extremely sensitive to parameter drift",
         "motor gain down to 0.85 - a 15% loss - inflates the hover error from 4.8 mm to 396 mm, 82 times worse"),
        ("But PID is surprisingly immune to delay and noise",
         "60 ms delay still gives 4.8 mm, IMU noise 0.05 still gives 4.0 mm: pure feedback only loses phase margin, not steady-state accuracy"),
        ("BC degrades further",
         "0.926 m at 20% less mass (twice the PID), 0.488 m with uneven motors (2.5x) - it inherits the teacher, it does not surpass it"),
        ("Wind is the common weakness",
         "all three controllers sit at 0.85 to 1.28 m, which calls for integral action or a disturbance observer, not a bigger network"),
    ], size=10, gap=4)
    note(s, 40, """
Results two: the robustness matrix. Each row one perturbation, each column one controller, green is good.
PID is extremely sensitive to parameter drift: motor gain down to 0.85, a 15 percent loss, inflates the hover error from 4.8 millimetres to 396 - 82 times worse.
But PID is surprisingly immune to delay and noise: 60 milliseconds delay still gives 4.8 millimetres; IMU noise 0.05 still gives 4.0.
BC degrades further: 0.926 metres at 20 percent less mass, twice the PID; 0.488 metres with uneven motors, 2.5 times - it inherits the teacher, it does not surpass it.
And wind is the common weakness: all three sit at 0.85 to 1.28 metres - which calls for integral action or a disturbance observer, not a bigger network.
""")

    # ------------------------------------------------ 11 Discussion
    s = new(prs); pg += 1
    title_bar(s, "Discussion: Why Learning Did Not Beat PID", "Discussion - Three Levels")
    pic(s, FIG / "fig7_ppo_curves.png", Inches(0.3), Inches(1.0), Inches(6.3), Inches(2.6))
    box(s, Inches(0.35), Inches(3.75), Inches(6.2), Inches(0.72),
        "PPO's negative result: hover converges (0.127 -> 0.047 m),\ncircle diverges (0.87 -> 1.65 m, 100% crash)",
        RGBColor(0xFB, 0xE5, 0xE5), text_color=ACCENT, size=10, bold=False)
    txt(s, Inches(0.35), Inches(4.62), Inches(6.2), Inches(1.9),
        "Not a tuning issue: four action spaces, many hyper-parameters,\n"
        "and BC warm-starting were all tried - dynamic tasks always crashed.\n\n"
        "Mechanism: exceeding 1 rad of attitude is fatal (narrow feasible set)\n"
        "+ 20 ms control period against a 167 ms attitude constant\n"
        "+ on-policy rollouts are discarded after each update",
        size=10, color=DARK, spacing=1.4)
    reasons = [
        ("Information structure",
         "the PID encodes \"error -> acceleration -> thrust\" explicitly; a network can only approximate it from data, and the residual is amplified by the double integrator"),
        ("Data coverage",
         "demonstrations cover a narrow tube; a 20% mass change puts the state outside it. Randomization widens coverage but degrades demonstration quality"),
        ("Objective mismatch",
         "BC minimises action L2 distance while the task cares about trajectory RMSE; a 1% action error becomes phase lag on a circle"),
    ]
    y = Inches(1.0)
    for head, body in reasons:
        box(s, Inches(6.8), y, Inches(1.55), Inches(1.35), head, PRIMARY, size=10)
        txtmid(s, Inches(8.5), y, Inches(4.4), Inches(1.35), body,
               size=10, color=DARK, spacing=1.35)
        y += Inches(1.5)
    box(s, Inches(6.8), Inches(5.6), Inches(6.1), Inches(0.95),
        "This task sits in classical control's comfort zone.\nFor learning to win, the model must be unknown or the disturbance complex.",
        LIGHT, text_color=ACCENT, size=10.5, bold=False)
    note(s, 30, """
Discussion: why did learning not beat PID? Three levels.
Information structure: the PID encodes error, acceleration, thrust explicitly; a network can only approximate it, and the residual is amplified by the double integrator.
Data coverage: demonstrations cover a narrow tube; a 20 percent mass change puts the state outside it.
Objective mismatch: BC minimises action L2 distance, while the task cares about trajectory RMSE.
And PPO's negative result is not a tuning issue: four action spaces, many hyper-parameters and BC warm-starting were all tried.
This task sits in classical control's comfort zone. For learning to win, the model must be unknown or the disturbance complex.
""")

    # ------------------------------------------------ 12 Conclusions
    s = new(prs); pg += 1
    title_bar(s, "Conclusions and Future Work", "Conclusions")
    bullets(s, Inches(0.55), Inches(1.1), Inches(12.25), [
        ("Feasibility",
         "BC trains a neural guidance law from scratch that matches the cascaded PID on hover (4.8 mm) with zero crashes"),
        ("Accuracy bound",
         "dynamic tasks are within 3x of PID and stop improving with more training, limited by action-level supervision"),
        ("Robustness bound",
         "BC degrades worse than PID under mass and motor shifts (up to 2.5x), confirming \"inherits but does not surpass\""),
        ("End-to-end RL",
         "PPO converges on hover but diverges on dynamic tasks, exposing the narrow feasible set and the on-policy sample cost"),
        ("Methodological takeaway",
         "for known-model, fast-dynamics control, structured classical control remains a strong baseline; "
         "learning belongs as a compensator for the unmodelled part"),
    ], size=11, gap=5)
    box(s, Inches(0.5), Inches(3.85), Inches(6.05), Inches(2.3),
        "Limitations\n\n- no aerodynamic drag or ground effect\n- thrust saturation and thermal drift ignored\n"
        "- no hardware-in-the-loop or flight test\n- no parallel environments for faster sampling",
        LIGHT, text_color=PRIMARY, size=10, bold=False)
    box(s, Inches(6.75), Inches(3.85), Inches(6.05), Inches(2.3),
        "Future work\n\n- residual learning: a = a_PID + alpha * pi(s), never below baseline\n"
        "- differentiable simulation with a trajectory-level loss\n- parallel rollouts to raise PPO throughput\n- deploy on PX4 SITL for hardware-in-the-loop",
        RGBColor(0xEF, 0xF6, 0xF0), text_color=GREEN, size=10, bold=False)
    box(s, Inches(0.5), Inches(6.35), Inches(12.3), Inches(0.55),
        "Thank you - questions are welcome.  All code and experiments are reproducible: "
        "quadenv.py -> pid.py -> bc_pretrain.py -> evaluate.py",
        PRIMARY, size=11)
    note(s, 20, """
Conclusions.
Feasibility: behavior cloning matches the PID on hover - 4.8 millimetres, zero crashes.
Accuracy bound: within three times of PID on dynamic tasks.
Robustness bound: worse than PID under mass and motor shifts.
End-to-end PPO: converges on hover, diverges on dynamic tasks.
Methodological takeaway: for known-model, fast-dynamics control, structured classical control remains a strong baseline.
Thank you - questions are welcome.
""")

    prs.save(str(OUT))
    print(f"English deck saved: {OUT}  ({pg} slides)")


# ---- tiny helper so the constant block stays readable
def RGBColor_COMPAT():
    from pptx.dml.color import RGBColor
    return RGBColor(0xC3, 0xD1, 0xE8)


if __name__ == "__main__":
    build_en()
