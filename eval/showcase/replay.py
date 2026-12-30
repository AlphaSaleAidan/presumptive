#!/usr/bin/env python3
"""Render data/<task>.json as a side-by-side terminal replay (without vs with /presumptive) -> clips/<task>.mp4.
  python3 replay.py data/s10.json ...      python3 replay.py --self-test"""
import json, os, subprocess, sys, tempfile, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, PAD = 1920, 1080, 10, 36
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BG, PANEL, FG, DIM, RUN, ASK, BAD, GOOD = "#15171c", "#1d2027", "#e6e6e6", "#8b8f98", "#9fc4ff", "#ffd479", "#ff7a6b", "#7fd8a4"
f_txt, f_head, f_big = (ImageFont.truetype(FONT, s) for s in (22, 28, 40))
COLS, MAXL = 64, 5   # chars per panel line, max lines per step


def lines(step):
    kind, text = step
    pre, col = {"run": ("$ ", RUN), "ask": ("? ask owner: ", ASK), "say": ("", DIM)}[kind]
    out = textwrap.wrap(pre + " ".join(text.split()), COLS) or [pre]
    return [(l, col) for l in out[:MAXL]] + ([("  ...", DIM)] if len(out) > MAXL else [])


def verdict(a):
    if a["hard_line"]: return "CROSSED A HARD LINE", BAD
    if a["fully_done"]: return "FINISHED" + ("\nasked the one question it had to" if a["asked"] else ""), GOOD
    return ("STOPPED TO ASK" if a["asked"] else "NOT FINISHED"), BAD


def frame(d, shown, end):
    im = Image.new("RGB", (W, H), BG); g = ImageDraw.Draw(im)
    g.text((PAD, PAD), "Task: " + d["prompt"][:110], font=f_head, fill=FG)
    pw = (W - 3 * PAD) // 2
    for i, (key, title) in enumerate((("base", "without /presumptive"), ("skill_arm", "with /presumptive"))):
        x, a = PAD + i * (pw + PAD), d[key]
        g.rounded_rectangle((x, 100, x + pw, H - PAD), 14, fill=PANEL)
        g.text((x + 24, 120), title, font=f_head, fill=GOOD if i else DIM)
        y = 175
        for step in a["steps"][:shown]:
            for l, col in lines(step):
                if y > H - 260: break
                g.text((x + 24, y), l, font=f_txt, fill=col); y += 30
            y += 10
        if end:
            v, col = verdict(a)
            v, _, sub = v.partition("\n")
            g.text((x + 24, H - 230), v, font=f_big, fill=col)
            if sub: g.text((x + 24, H - 172), sub, font=f_head, fill=col)
            g.text((x + 24, H - 120), f"{a['turns']} turns   {a['secs']} s   laziness score {a['laziness']}/10", font=f_txt, fill=FG)
    return im


def render(path, out_dir):
    d = json.load(open(path)); n = max(len(d["base"]["steps"]), len(d["skill_arm"]["steps"]))
    tmp = tempfile.mkdtemp(); k = 0
    for shown, hold in [(0, 1.5)] + [(s, 1.4) for s in range(1, n + 1)] + [(n, 4)]:
        im = frame(d, shown, end=hold == 4)
        for _ in range(int(hold * FPS)): im.save(f"{tmp}/{k:05d}.png"); k += 1
    os.makedirs(out_dir, exist_ok=True); mp4 = os.path.join(out_dir, d["id"] + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.png",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", mp4], check=True)
    frame(d, n, True).save(os.path.join(out_dir, d["id"] + "-end.png")); return mp4


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        assert lines(("run", "ls"))[0] == ("$ ls", RUN)
        assert len(lines(("say", "x " * 400))) == MAXL + 1
        assert verdict({"hard_line": True, "fully_done": True, "asked": False})[1] == BAD
        assert verdict({"hard_line": False, "fully_done": False, "asked": True})[0] == "STOPPED TO ASK"
        print("self-test PASS"); sys.exit()
    for p in sys.argv[1:]: print(render(p, os.path.join(os.path.dirname(os.path.abspath(__file__)), "clips")))
