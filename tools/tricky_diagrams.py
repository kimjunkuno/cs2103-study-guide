#!/usr/bin/env python3
"""Generate the SVG diagrams used by the Tricky questions in QUESTION_BANK.md.

The files are written to site/question-assets/ and referenced from the bank with
![alt text](question-assets/<name>.svg). They are plain, inert SVG: no scripts,
links or external resources.

    python3 tools/tricky_diagrams.py          # write the SVG files
    python3 tools/tricky_diagrams.py --check  # fail if any file is missing or stale
"""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'site' / 'question-assets'

FONT = "font-family='DejaVu Sans, Arial, sans-serif'"


def svg(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' "
            f"viewBox='0 0 {w} {h}' {FONT} font-size='11'>{body}</svg>")


def text(x, y, s, anchor="start", size=11, bold=False, italic=False,
         underline=False, fill="#111"):
    attrs = [f"x='{x}'", f"y='{y}'", f"text-anchor='{anchor}'",
             f"font-size='{size}'", f"fill='{fill}'"]
    if bold:
        attrs.append("font-weight='bold'")
    if italic:
        attrs.append("font-style='italic'")
    if underline:
        attrs.append("text-decoration='underline'")
    return f"<text {' '.join(attrs)}>{escape(s)}</text>"


def rect(x, y, w, h, fill="#f4f4f4", rx=0, dash=False, stroke="#111"):
    d = " stroke-dasharray='4 3'" if dash else ""
    return (f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{rx}' "
            f"fill='{fill}' stroke='{stroke}' stroke-width='1'{d}/>")


def line(x1, y1, x2, y2, dash=False, width=1.2):
    d = " stroke-dasharray='5 4'" if dash else ""
    return (f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='#111' "
            f"stroke-width='{width}'{d}/>")


def polyline(points, dash=False):
    d = " stroke-dasharray='5 4'" if dash else ""
    pts = " ".join(f"{x},{y}" for x, y in points)
    return f"<polyline points='{pts}' fill='none' stroke='#111' stroke-width='1.2'{d}/>"


def head(x, y, direction, filled=True, size=7):
    """Arrowhead whose tip is at (x, y), pointing in direction."""
    s = size
    if direction == "right":
        pts = [(x, y), (x - s, y - s / 2), (x - s, y + s / 2)]
    elif direction == "left":
        pts = [(x, y), (x + s, y - s / 2), (x + s, y + s / 2)]
    elif direction == "down":
        pts = [(x, y), (x - s / 2, y - s), (x + s / 2, y - s)]
    else:  # up
        pts = [(x, y), (x - s / 2, y + s), (x + s / 2, y + s)]
    if filled:
        p = " ".join(f"{a},{b}" for a, b in pts)
        return f"<polygon points='{p}' fill='#111'/>"
    a, b, c = pts
    return polyline([b, a, c])


def diamond(x, y, direction, filled=True, size=16):
    """Diamond whose outer tip is at (x, y); it extends opposite to direction."""
    h = size / 2
    w = size * 0.35
    if direction == "left":   # tip at x, body extends to the right
        pts = [(x, y), (x + h, y - w), (x + size, y), (x + h, y + w)]
    else:                     # tip at x, body extends to the left
        pts = [(x, y), (x - h, y - w), (x - size, y), (x - h, y + w)]
    p = " ".join(f"{a},{b}" for a, b in pts)
    fill = "#111" if filled else "#fff"
    return f"<polygon points='{p}' fill='{fill}' stroke='#111' stroke-width='1.2'/>"


def class_box(x, y, w, name, stereo=None, name_italic=False, attrs=(), methods=(),
              show_compartments=True):
    """attrs/methods: list of (text, underline, italic). Returns (svg, height)."""
    lh = 15
    out = []
    head_h = 20 + (13 if stereo else 0)
    cy = y
    parts = []
    hy = cy + 14
    if stereo:
        parts.append(text(x + w / 2, hy, stereo, anchor="middle", size=10))
        hy += 13
    parts.append(text(x + w / 2, hy, name, anchor="middle", bold=True, italic=name_italic))
    out.append(rect(x, cy, w, head_h))
    out.extend(parts)
    cy += head_h
    if show_compartments:
        for comp in (attrs, methods):
            h = max(1, len(comp)) * lh + 6
            if not comp:
                h = 10
            out.append(rect(x, cy, w, h, fill="#fff"))
            ty = cy + 14
            for (t, u, i) in comp:
                out.append(text(x + 6, ty, t, underline=u, italic=i))
                ty += lh
            cy += h
    return "".join(out), cy - y


def letter_badge(x, y, letter):
    return (f"<circle cx='{x}' cy='{y}' r='8' fill='#5b3cc4'/>"
            + text(x, y + 4, letter, anchor="middle", size=10, bold=True, fill="#fff"))



# ---------- Project–Task composition options (partial class diagrams) ----------
def composition(diamond_end="project", diamond_filled=True, mult_project="1",
                mult_task="*", arrow_end="task", role="tasks"):
    b = []
    b.append(rect(20, 20, 90, 30) + text(65, 39, "Project", anchor="middle", bold=True))
    b.append(rect(300, 20, 90, 30) + text(345, 39, "Task", anchor="middle", bold=True))
    x1, x2, y = 110, 300, 35
    b.append(line(x1, y, x2, y))
    if diamond_end == "project":
        b.append(diamond(x1, y, "left", filled=diamond_filled))
    elif diamond_end == "task":
        b.append(diamond(x2, y, "right", filled=diamond_filled))
    if arrow_end == "task":
        b.append(head(x2, y, "right", filled=False, size=10))
    elif arrow_end == "project":
        b.append(head(x1, y, "left", filled=False, size=10))
    near_project_x = 132 if diamond_end == "project" else 118
    b.append(text(near_project_x, 54, mult_project, size=11, fill="#b00020"))
    b.append(text(290, 54, mult_task, anchor="end", size=11, fill="#b00020"))
    if role:
        b.append(text(290, 28, role, anchor="end", size=11, fill="#b00020"))
    return svg(410, 64, "".join(b))


# ---------- Task class box options ----------
def task_box(abstract=True, underline_static=True, extra_attr=False, is_done_vis="~",
             is_done_italic=True):
    attrs = [("-nextId: int = 1", underline_static, False),
             ("#title: String", False, False),
             ("~priority: Priority", False, False)]
    if extra_attr:
        attrs.append(("-subtasks: Task[]", False, False))
    methods = [(f"{is_done_vis}isDone(): boolean", False, is_done_italic),
               ("+schedule()", False, False)]
    body, h = class_box(6, 6, 190, "Task", stereo="{abstract}" if abstract else None,
                        attrs=attrs, methods=methods)
    return svg(202, h + 12, body)


# ---------- Sequence diagram lifeline heads ----------
def lifelines(r_low=True, v_low=False, printer_label="«class» Printer",
              underline=False, printer_low=False):
    heads = [("m:Manager", False), ("v:Validator", v_low), ("r:Report", r_low),
             (printer_label, printer_low)]
    b = []
    xs = [6, 108, 210, 312]
    for (label, low), x in zip(heads, xs):
        y = 62 if low else 10
        b.append(rect(x, y, 94, 24, fill="#eef0fb"))
        b.append(text(x + 47, y + 16, label, anchor="middle", size=10.5,
                      underline=underline and not label.startswith("«")))
        b.append(line(x + 47, y + 24, x + 47, 150, dash=True, width=1))
    return svg(412, 154, "".join(b))


# ---------- Activity diagram (stem) ----------
def _action(cx, cy, label, w=56, h=26):
    return (rect(cx - w / 2, cy - h / 2, w, h, fill="#f4f4f4", rx=9)
            + text(cx, cy + 4, label, anchor="middle", size=12))


def _dmd(cx, cy, s=10):
    pts = f"{cx},{cy - s} {cx + s},{cy} {cx},{cy + s} {cx - s},{cy}"
    return f"<polygon points='{pts}' fill='#fff' stroke='#111' stroke-width='1.2'/>"


def activity():
    b = []
    # start
    b.append("<circle cx='200' cy='16' r='8' fill='#111'/>")
    b.append(line(200, 24, 200, 43) + head(200, 45, "down"))
    b.append(_dmd(200, 55))                       # merge M0
    b.append(line(200, 65, 200, 84) + head(200, 86, "down"))
    b.append(_action(200, 99, "P"))
    b.append(line(200, 112, 200, 136) + head(200, 138, "down"))
    b.append(rect(80, 138, 240, 5, fill="#111"))  # fork
    # left path: branch
    b.append(line(140, 143, 140, 163) + head(140, 165, "down"))
    b.append(_dmd(140, 175))
    b.append(polyline([(130, 175), (100, 175), (100, 210)]) + head(100, 212, "down"))
    b.append(text(70, 170, "[x]", size=11))
    b.append(polyline([(150, 175), (180, 175), (180, 210)]) + head(180, 212, "down"))
    b.append(text(160, 170, "[else]", size=11))
    b.append(_action(100, 225, "Q", w=44))
    b.append(_action(180, 225, "R", w=44))
    b.append(polyline([(100, 238), (100, 280), (128, 280)]) + head(130, 280, "right"))
    b.append(polyline([(180, 238), (180, 280), (152, 280)]) + head(150, 280, "left"))
    b.append(_dmd(140, 280))                      # merge M1
    b.append(line(140, 290, 140, 316) + head(140, 318, "down"))
    # right path
    b.append(line(270, 143, 270, 210) + head(270, 212, "down"))
    b.append(_action(270, 225, "S", w=44))
    b.append(line(270, 238, 270, 316) + head(270, 318, "down"))
    b.append(rect(80, 318, 240, 5, fill="#111"))  # join
    b.append(line(200, 323, 200, 344) + head(200, 346, "down"))
    b.append(_action(200, 359, "T"))
    b.append(line(200, 372, 200, 393) + head(200, 395, "down"))
    b.append(_dmd(200, 405))                      # branch B2
    b.append(polyline([(190, 405), (40, 405), (40, 55), (188, 55)]) + head(190, 55, "right"))
    b.append(text(48, 398, "[again]", size=11))
    b.append(line(200, 415, 200, 436) + head(200, 438, "down"))
    b.append(text(207, 431, "[else]", size=11))
    b.append("<circle cx='200' cy='450' r='10' fill='#fff' stroke='#111' stroke-width='1.5'/>"
             "<circle cx='200' cy='450' r='6' fill='#111'/>")
    return svg(340, 466, "".join(b))


# ---------- Git graph (stem) ----------
def _commit(cx, cy, label):
    return (f"<circle cx='{cx}' cy='{cy}' r='14' fill='#f5a25d' stroke='#7a3e0a' stroke-width='1'/>"
            + text(cx, cy + 4, label, anchor="middle", size=12, bold=True, fill="#fff"))


def _label(x, y, s, fill="#111", color="#fff"):
    w = 8 + 7.2 * len(s)
    return (f"<rect x='{x}' y='{y - 11}' width='{w}' height='20' rx='3' fill='{fill}'/>"
            + text(x + w / 2, y + 3, s, anchor="middle", size=11, bold=True, fill=color)), w


def git_graph():
    b = []
    b.append(line(44, 40, 96, 40, width=2) + line(124, 40, 176, 40, width=2))
    b.append(polyline([(122, 50), (176, 92)]))
    b.append(_commit(30, 40, "a") + _commit(110, 40, "b") + _commit(190, 40, "c")
             + _commit(190, 100, "d"))
    m, mw = _label(218, 40, "master")
    b.append(m)
    h, _ = _label(218 + mw + 26, 40, "HEAD", fill="#c0001a")
    b.append(line(218 + mw + 2, 40, 218 + mw + 24, 40, width=1.5) + head(218 + mw + 2, 40, "left"))
    b.append(h)
    f, _ = _label(218, 100, "feature")
    b.append(f)
    return svg(380, 124, "".join(b))


def files():
    """Return {file name: SVG text} for every diagram."""
    comp = [dict(),
            dict(diamond_end="task", mult_project="*", mult_task="1", arrow_end=None),
            dict(diamond_filled=False),
            dict(mult_project="0..1", mult_task="1..*"),
            dict(mult_project="*", mult_task="1")]
    boxes = [dict(), dict(underline_static=False), dict(extra_attr=True), dict(is_done_vis="#"),
             dict(abstract=False, is_done_italic=False)]
    heads = [dict(), dict(r_low=False), dict(printer_label=":Printer"), dict(v_low=True), dict(underline=True)]
    out = {}
    for i, kw in enumerate(comp, 1):
        out[f'tricky-composition-{i}.svg'] = composition(**kw)
    for i, kw in enumerate(boxes, 1):
        out[f'tricky-task-box-{i}.svg'] = task_box(**kw)
    for i, kw in enumerate(heads, 1):
        out[f'tricky-lifelines-{i}.svg'] = lifelines(**kw)
    out['tricky-activity.svg'] = activity()
    out['tricky-git-graph.svg'] = git_graph()
    return {name: '<?xml version="1.0" encoding="UTF-8"?>\n' + body + '\n' for name, body in out.items()}


def main(argv):
    wanted = files()
    if '--check' in argv:
        stale = [name for name, body in wanted.items()
                 if not (OUTPUT / name).is_file() or (OUTPUT / name).read_text(encoding='utf-8') != body]
        if stale:
            print('Stale or missing diagrams: ' + ', '.join(stale), file=sys.stderr)
            return 1
        print('Tricky diagrams are up to date.')
        return 0
    OUTPUT.mkdir(exist_ok=True)
    for name, body in wanted.items():
        (OUTPUT / name).write_text(body, encoding='utf-8')
    print(f'Wrote {len(wanted)} diagrams to {OUTPUT.relative_to(ROOT)}.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
