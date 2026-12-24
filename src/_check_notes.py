from pptx import Presentation
p = Presentation(r"D:\机器学习项目\drone_rl\Quadrotor_Tracking_5min_EN.pptx")
for i, s in enumerate(p.slides, 1):
    t = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
    head = t.split("\n")[0] if t else "(none)"
    print(f"slide {i:2d}  notes={len(t):4d} chars  | {head}")
