#!/usr/bin/env python3
"""Draws an n8n map as a tall, phone-readable picture next to it (<name>.png). Nodes, arrows and grid slots all come from
the workflow JSON (slot = position // (500, 180)). Run: python3 render_flow.py presumptive-flow.json"""
import json, pathlib, sys
from PIL import Image, ImageDraw, ImageFont

W, BW, BH, GAP, TOP = 1020, 440, 104, 54, 130
X = [36, 540]
def face(name, size):
    try: return ImageFont.truetype(name, size)
    except OSError: return ImageFont.load_default(size)  # no DejaVu installed
font, title, small = face("DejaVuSans-Bold.ttf", 28), face("DejaVuSans-Bold.ttf", 32), face("DejaVuSans.ttf", 21)
STYLE = {"if": ("#fff4dc", "#c98a00"), "ASK": ("#fde8e8", "#c0392b"), "Stop at": ("#fde8e8", "#c0392b"),
         "Merge": ("#e3f5e8", "#23854a"), "REPORT done": ("#e5eefc", "#2c62c9"),
         "REPORT": ("#eef0f4", "#5b6475")}


def render(path):
    wf = json.loads(path.read_text())
    real = {n["name"]: n for n in wf["nodes"] if not n["type"].endswith("stickyNote")}
    slot = {k: (n["position"][0] // 500, n["position"][1] // 180) for k, n in real.items()}
    assert len(set(slot.values())) == len(slot), "two nodes share a grid slot"
    H = TOP + (max(r for _, r in slot.values()) + 1) * (BH + GAP) + 20
    im = Image.new("RGB", (W, H), "#f7f8fa"); d = ImageDraw.Draw(im)
    d.text((32, 28), wf["name"], font=title, fill="#1d2330")
    d.text((32, 76), f"n8n workflow {path.name}, {len(real)} steps. Yes goes right or loops back. No goes down.", font=small,
           fill="#5b6475")

    def box(name):
        c, r = slot[name]; x, y = X[c], TOP + r * (BH + GAP); return x, y, x + BW, y + BH

    def arrow(a, b, label):
        ax0, ay0, ax1, ay1 = box(a); bx0, by0, bx1, by1 = box(b)
        if by0 < ay0:
            p, q = (ax0, (ay0 + ay1) // 2), (bx0, (by0 + by1) // 2)
            d.line([p, (10, p[1]), (10, q[1]), q], fill="#8a93a6", width=3)
            tip = [(q[0] - 12, q[1] - 8), (q[0] - 12, q[1] + 8), q]
            d.text((14, ay1 + 6), label, font=small, fill="#5b6475")
            label = ""
        elif bx1 < ax0:
            p, q = ((ax0 + ax1) // 2, ay1), (bx1 - 32, by0)
            d.line([p, (p[0], ay1 + GAP // 2), (q[0], ay1 + GAP // 2), q], fill="#8a93a6", width=3)
            tip = [(q[0] - 8, q[1] - 12), (q[0] + 8, q[1] - 12), q]
        else:
            right = bx0 > ax1
            p, q = (((ax1, (ay0 + ay1) // 2), (bx0, (by0 + by1) // 2)) if right else
                    (((ax0 + ax1) // 2, ay1), ((bx0 + bx1) // 2, by0)))
            d.line([p, q], fill="#8a93a6", width=3)
            tip = ([(q[0] - 12, q[1] - 8), (q[0] - 12, q[1] + 8), q] if right else
                   [(q[0] - 8, q[1] - 12), (q[0] + 8, q[1] - 12), q])
        d.polygon(tip, fill="#8a93a6")
        if label: d.text((p[0] + 10, p[1] - 30) if q[0] > p[0] else (p[0] + 10, p[1] + 6), label, font=small,
                         fill="#5b6475")

    for src, v in wf["connections"].items():
        is_if = real[src]["type"].endswith(".if")
        for out, targets in enumerate(v["main"]):
            for t in targets: arrow(src, t["node"], ("yes" if out == 0 else "no") if is_if else "")

    def wrap(text, width):
        lines, cur = [], ""
        for w in text.split():
            if d.textlength((cur + " " + w).strip(), font=font) > width: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return lines + [cur]

    for name, n in real.items():
        x0, y0, x1, y1 = box(name)
        fill, edge = STYLE["if"] if n["type"].endswith(".if") else next(
            (v for k, v in STYLE.items() if name.startswith(k)), ("#ffffff", "#5b6475"))
        d.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=fill, outline=edge, width=3)
        lines = wrap(name, BW - 28); lh = 32; ty = (y0 + y1) // 2 - len(lines) * lh // 2
        assert len(lines) <= 3, f"label too long for its box: {name}"
        for i, ln in enumerate(lines): d.text((x0 + 14, ty + i * lh), ln, font=font, fill="#1d2330")
    out = path.with_suffix(".png"); im.save(out, optimize=True)
    print(out, im.size, len(real), "nodes drawn")


for path in sys.argv[1:] or [pathlib.Path(__file__).with_name("presumptive-flow.json")]:
    render(pathlib.Path(path))
