#!/usr/bin/env python3
"""Fun loader for /presumptive setup: an apple tree ripens while the scan reads your history.

usage: loading.py [--seconds 4] [--type rules/type.json] [--level balanced] | --self-test
Colours come from the repo cover (parchment, leaf green, apple red, bark).
"""
import json, sys, time

LEAF, RED, UNRIPE, BARK, PARCH, DIM = "94;122;58", "184;56;42", "150;170;70", "107;74;46", "233;220;192", "150;140;120"
STEPS = ["Reading your settings", "Reading your CLAUDE.md rules", "Counting how often you say 'just do it'",
         "Weighing speed vs caution", "Checking who signs off", "Tasting cost vs quality", "Picking your 4 letters"]
# apple slots on the crown: (row, col)
SLOTS = [(1, 6), (1, 12), (2, 3), (2, 9), (2, 15), (3, 5), (3, 13)]
CROWN = ["     .-~~~~~~-.     ", "   .~  ~  ~  ~ ~.   ", "  (  ~   ~   ~   )  ", "   ~.  ~   ~  .~    ", "     '~~-..-~~'     "]
TRUNK = ["        |  |        ", "        |  |        ", "  ______|__|______  "]


def c(rgb, s, bold=False):
    return f"\033[{'1;' if bold else ''}38;2;{rgb}m{s}\033[0m"


def frame(t, spin):
    """t in [0,1]. Returns the frame as a list of lines."""
    ripe = int(t * len(SLOTS) + 1e-9)
    rows = [list(r) for r in CROWN]
    out = []
    for i, (r, col) in enumerate(SLOTS):
        rows[r][col] = "\0" if i < ripe else ("\1" if i == ripe else rows[r][col])
    for r in rows:
        s = "".join(r)
        s = c(LEAF, s).replace("\0", c(RED, "●", True) + f"\033[38;2;{LEAF}m").replace("\1", c(UNRIPE, "●") + f"\033[38;2;{LEAF}m")
        out.append("  " + s)
    basket = c(RED, "●", True) * ripe
    out += ["  " + c(BARK, TRUNK[0]), "  " + c(BARK, TRUNK[1]), "  " + c(BARK, TRUNK[2]) + "  basket: " + basket]
    step = STEPS[min(int(t * len(STEPS)), len(STEPS) - 1)]
    bar_w = 28
    fill = int(t * bar_w)
    bar = c(RED, "━" * fill, True) + c(DIM, "━" * (bar_w - fill))
    out += ["", f"  {c(LEAF, '◐◓◑◒'[spin % 4])} {c(PARCH, step + '...')}", f"  {bar} {c(PARCH, f'{int(t * 100):3d}%')}"]
    return out


def play(seconds, type_path=None, level=None, fps=12):
    n = max(1, int(seconds * fps))
    sys.stdout.write("\033[?25l")
    try:
        for i in range(n + 1):
            lines = frame(i / n, i)
            sys.stdout.write("\n".join(lines) + "\n")
            sys.stdout.flush()
            if i < n:
                time.sleep(1 / fps)
                sys.stdout.write(f"\033[{len(lines)}F\033[J")
    finally:
        sys.stdout.write("\033[?25h")
    if type_path:
        t = json.load(open(type_path))
        print(f"\n  {c(PARCH, 'Your decision type:')} {c(RED, t['type'], True)} {c(LEAF, t['name'], True)}")
        print(f"  {c(DIM, t['line'])}")
    if level:
        print(f"\n  {c(DIM, 'Presumptive Level:')} {c(RED, level, True)}")


def self_test():
    for t in (0, 0.3, 0.99, 1):
        f = frame(t, 1)
        assert len(f) == 11, len(f)
    assert frame(1, 0)[7].count("●") == len(SLOTS)  # all apples in the basket at the end
    assert "100%" in frame(1, 0)[-1] and "  0%" in frame(0, 0)[-1]
    print("self-test PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--self-test"]:
        self_test()
    else:
        opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
        play(float(opt("--seconds", 4)), opt("--type"), opt("--level"))
