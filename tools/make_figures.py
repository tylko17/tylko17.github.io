"""Builds assets/figures.js: the charts and diagrams on the project pages, as inline SVG.

The SVGs use currentColor and CSS classes (see .fig in assets/site.css), so they follow the
light/dark theme. Each figure has a full version (with labels) and, where the home page needs
one, a "-mini" version with no text for the hover preview.

Reads the real project data from ~/Projects. Run with the JWST project's venv (it has pandas):

    ~/Projects/jwst-forbush/.venv/bin/python tools/make_figures.py
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import pandas as pd

HOME = Path.home() / "Projects"
OUT = Path(__file__).resolve().parents[1] / "assets" / "figures.js"
sys.path.insert(0, str(HOME / "jwst-forbush" / "src"))
from fd_events import load_station  # noqa: E402

FIGS: dict[str, str] = {}


def f(x: float) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


def svg(name: str, w: int, h: int, body: str, label: str) -> None:
    FIGS[name] = (f'<svg class="fig" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" '
                  f'preserveAspectRatio="xMidYMid meet">{body}</svg>')


class Axes:
    """Linear (or log10) mapping from data to a plot box inside the viewBox."""

    def __init__(self, x0, x1, y0, y1, box, logx=False):
        self.x0, self.x1, self.y0, self.y1, self.logx = x0, x1, y0, y1, logx
        self.L, self.T, self.R, self.B = box

    def X(self, x):
        if self.logx:
            x = math.log10(x)
        return self.L + (x - self.x0) / (self.x1 - self.x0) * (self.R - self.L)

    def Y(self, y):
        return self.B - (y - self.y0) / (self.y1 - self.y0) * (self.B - self.T)


def text(x, y, s, cls="lbl", anchor="start", extra=""):
    return f'<text class="{cls}" x="{f(x)}" y="{f(y)}" text-anchor="{anchor}"{extra}>{s}</text>'


def line(x1, y1, x2, y2, cls):
    return f'<line class="{cls}" x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}"/>'


def poly(pts, cls):
    return f'<polyline class="{cls}" points="{" ".join(f(x) + "," + f(y) for x, y in pts)}"/>'


# ---------------------------------------------------------------- JWST
def jwst():
    root = HOME / "jwst-forbush"
    ex = pd.read_csv(root / "data/processed/event_exposures.csv")
    oulu = load_station("OULU")
    t = ex[ex.event == "2025-06-02"]
    tmin = pd.Timestamp("2025-06-02 01:30")
    ref = t[t.pre & ~t.sep].oulu_raw.mean()
    o = oulu[tmin - pd.Timedelta(days=8):tmin + pd.Timedelta(days=15)]
    od = (o.index - tmin).total_seconds() / 86400
    ov = 100 * (o / ref - 1)
    ok = t[t.usable]

    def event(mini):
        w, h = (480, 300) if mini else (880, 440)
        box = (14, 14, w - 14, h - 14) if mini else (64, 24, w - 24, h - 56)
        a = Axes(-8, 15, -24, 7, box)
        b = []
        if not mini:
            for y in (-20, -15, -10, -5, 5):
                b.append(line(a.L, a.Y(y), a.R, a.Y(y), "grid"))
                b.append(text(a.L - 10, a.Y(y) + 4, f"{y:+d}".replace("-", "−"), "tick", "end"))
            for x in (-5, 0, 5, 10, 15):
                b.append(text(a.X(x), a.B + 22, f"{x:+d}".replace("-", "−").replace("+0", "0"), "tick", "middle"))
            b.append(text(a.L - 10, a.Y(0) + 4, "0", "tick", "end"))
            b.append(text((a.L + a.R) / 2, h - 8, "Days from the Oulu minimum, 2 June 2025", "lbl", "middle"))
            b.append(text(a.L, 12, "Change from the pre-event rate (%)", "lbl"))
        b.append(line(a.L, a.Y(0), a.R, a.Y(0), "ax"))
        pts = [(a.X(x), a.Y(y)) for x, y in zip(od, ov) if -8 <= x <= 15]
        b.append(poly(pts, "ln"))
        for _, r in ok.iterrows():
            x = a.X(r["dt"])
            if not mini:
                b.append(line(x, a.Y(r.rel - r.rel_err), x, a.Y(r.rel + r.rel_err), "err"))
            b.append(f'<circle class="pt" cx="{f(x)}" cy="{f(a.Y(r.rel))}" r="{4.5 if mini else 4.5}"/>')
        if not mini:
            b.append(text(a.X(5.6), a.Y(-6.2), "Oulu neutron monitor, on the ground", "lbl"))
            b.append(text(a.X(2.4), a.Y(-20.6), "JWST NIRSpec darks, at L2", "lbl"))
        return "".join(b)

    svg("jwst-event", 880, 440, event(False),
        "June 2025 Forbush decrease: JWST drops about 20 percent while the Oulu neutron monitor drops about 11 percent")
    svg("jwst-event-mini", 480, 300, event(True), "June 2025 Forbush decrease seen by JWST and a neutron monitor")

    # Paired scatter, all events
    c = ex[ex.usable]
    x, y = c.oulu.values, c.rel.values
    slope = float((x * y).sum() / (x * x).sum())
    resid = y - slope * x
    s_err = float(resid.std(ddof=1) / math.sqrt((x * x).sum()))
    w, h = 640, 520
    a = Axes(-14, 4, -24, 10, (64, 24, w - 24, h - 56))
    b = []
    for yy in (-20, -15, -10, -5, 0, 5):
        b.append(line(a.L, a.Y(yy), a.R, a.Y(yy), "grid" if yy else "ax"))
        b.append(text(a.L - 10, a.Y(yy) + 4, str(yy).replace("-", "−"), "tick", "end"))
    for xx in (-12, -8, -4, 0, 4):
        b.append(text(a.X(xx), a.B + 22, str(xx).replace("-", "−"), "tick", "middle"))
    b.append(line(a.X(0), a.T, a.X(0), a.B, "ax"))
    b.append(line(a.X(-13.5), a.Y(-13.5), a.X(4), a.Y(4), "ref"))
    b.append(line(a.X(-13.5), a.Y(-13.5 * slope), a.X(4), a.Y(4 * slope), "fit"))
    for xi, yi in zip(x, y):
        b.append(f'<circle class="pt" cx="{f(a.X(xi))}" cy="{f(a.Y(yi))}" r="4"/>')
    b.append(text(a.X(-13.2), a.Y(-10.4), "1 : 1", "lbl mute"))
    b.append(text(a.X(-13.2), a.Y(7.2), f"JWST = {slope:.2f} ± {s_err:.2f} × Oulu", "lbl"))
    b.append(text((a.L + a.R) / 2, h - 8, "Oulu change at the same time (%)", "lbl", "middle"))
    b.append(text(a.L, 12, "JWST change (%)", "lbl"))
    svg("jwst-scatter", w, h, "".join(b),
        f"JWST change against Oulu change for {len(c)} exposures in {c.event.nunique()} events; slope {slope:.2f}")
    print(f"jwst: slope {slope:.3f} ± {s_err:.3f}, n={len(c)}, events={c.event.nunique()}")


# ---------------------------------------------------------------- kickflip
def kickflip():
    rows = [("Before the board curriculum (v3 to v5)", 0, "2.2 s"), ("v6, iteration 100", 0, "3.5 s"),
            ("v6, iteration 700", 45, "8.1 s"), ("v6, iteration 900", 55, "8.3 s"),
            ("v6, iteration 1,100", 64, "8.7 s")]
    w, rh = 880, 46
    h = 40 + rh * len(rows) + 30
    a = Axes(0, 100, 0, 1, (330, 30, w - 90, h - 30))
    b = [line(a.X(90), 18, a.X(90), h - 22, "ref"),
         text(a.X(90), 12, "Milestone bar, 90%", "lbl", "middle")]
    for i, (name, pct, tob) in enumerate(rows):
        y = 40 + i * rh
        b.append(text(0, y + 5, name, "lbl"))
        b.append(line(a.X(0), y, a.X(100), y, "grid"))
        if pct:
            b.append(f'<rect class="bar" x="{f(a.X(0))}" y="{f(y - 7)}" width="{f(a.X(pct) - a.X(0))}" height="14"/>')
        b.append(text(a.X(0) + (a.X(pct) - a.X(0)) + 10, y + 5, f"{pct}%", "tick"))
        b.append(text(w, y + 5, tob, "tick mute", "end"))
    b.append(text(w, h - 4, "Mean time on board", "lbl mute", "end"))
    b.append(text(a.X(0), h - 4, "Episodes that stay on for the full 10 s, out of 64, with 0.5 m/s shoves", "lbl mute"))
    svg("kick-eval", w, h, "".join(b), "Balance success rate rises from 0 to 64 percent with the board curriculum")


# ---------------------------------------------------------------- symmetry fuzzer
def fuzzer():
    rs = [json.loads(l) for l in open(HOME / "symmetry-fuzzer/results/campaign-003/checks.jsonl")]
    order = ["translate", "rotate", "mirror", "permute", "batch"]
    names = {"translate": "Translate", "rotate": "Rotate", "mirror": "Mirror",
             "permute": "Permute bodies", "batch": "Batch"}
    rng = random.Random(3)

    def strip(mini):
        w = 480 if mini else 880
        rh = 44 if mini else 58
        h = (rh * len(order) + 10) if mini else (rh * len(order) + 70)
        L = 14 if mini else 150
        exact_x = L + (0 if mini else 10)
        a = Axes(-6, 3, 0, 1, (L + (30 if mini else 70), 10, w - 14, h - (10 if mini else 60)))
        b = []
        thr = a.X(0)
        b.append(line(thr, 4, thr, h - (6 if mini else 52), "fit"))
        if not mini:
            for e in range(-6, 4, 3):
                b.append(text(a.X(e), h - 34, "1" if e == 0 else "10<tspan dy='-6' font-size='9'>" + str(e).replace("-", "−") + "</tspan>", "tick", "middle"))
            b.append(text(exact_x + 18, h - 34, "exact", "tick", "middle"))
            b.append(text(thr + 8, 16, "tolerance", "lbl"))
            b.append(text((a.L + a.R) / 2, h - 8, "Largest disagreement in each check, as a multiple of its tolerance", "lbl", "middle"))
        for i, o in enumerate(order):
            yc = 10 + rh * i + rh / 2 + (14 if not mini else 0)
            vals = [r["max_ratio"] for r in rs if r["oracle"] == o]
            if not mini:
                b.append(text(0, yc + 4, names[o], "lbl"))
                fails = sum(v > 1 for v in vals)
                b.append(text(w, yc + 4, f"{fails}", "tick" if fails else "tick mute", "end"))
            for v in vals:
                if mini and (v < 1e-6 or (v <= 1 and rng.random() < 0.55)):
                    continue
                jy = yc + (rng.random() - 0.5) * rh * 0.62
                if v < 1e-6:
                    x = exact_x + rng.random() * 36
                else:
                    x = a.X(math.log10(min(v, 999)))
                cls = "pt hit" if v > 1 else "pt dim"
                b.append(f'<circle class="{cls}" cx="{f(x)}" cy="{f(jy)}" r="{2.6 if v > 1 else 1.7}"/>')
        if not mini:
            b.append(text(w, 16, "Failures", "lbl", "end"))
        return "".join(b)

    svg("fuzz-strip", 880, 58 * 5 + 70, strip(False),
        "3,000 checks from campaign 003; 35 exceed their tolerance, 27 of them under body permutation")
    svg("fuzz-strip-mini", 480, 44 * 5 + 10, strip(True), "Fuzzer campaign results")

    # The test loop, as a diagram.
    w, h = 880, 300
    def box(x, y, bw, s, cls="node"):
        return (f'<rect class="{cls}" x="{x}" y="{y}" width="{bw}" height="44" rx="2"/>'
                + text(x + bw / 2, y + 27, s, "lbl", "middle"))
    def arrow(x1, y1, x2, y2, lab=None, lx=None, ly=None):
        s = f'<path class="arw" d="M{f(x1)} {f(y1)} L{f(x2)} {f(y2)}" marker-end="url(#ah)"/>'
        if lab:
            s += text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 8, lab, "tick mute", "middle")
        return s
    b = ['<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
         '<path class="ahd" d="M0 1 L9 5 L0 9"/></marker></defs>']
    b.append(box(0, 30, 130, "Random scene s"))
    b.append(box(200, 30, 170, "Simulate s"))
    b.append(box(200, 170, 170, "Simulate T(s)"))
    b.append(box(440, 170, 170, "Map back with T⁻¹"))
    b.append(box(680, 100, 200, "Compare to noise floor", "node strong"))
    b.append(arrow(130, 52, 196, 52))
    b.append(f'<path class="arw" d="M65 74 L65 192 L196 192" marker-end="url(#ah)"/>')
    b.append(text(72, 150, "apply symmetry T", "tick mute"))
    b.append(arrow(370, 192, 436, 192))
    b.append(f'<path class="arw" d="M370 52 L640 52 L640 112 L676 112" marker-end="url(#ah)"/>')
    b.append(f'<path class="arw" d="M610 192 L640 192 L640 132 L676 132" marker-end="url(#ah)"/>')
    b.append(text(780, 176, "agree: pass", "tick mute", "middle"))
    b.append(f'<path class="arw" d="M780 144 L780 230 L620 230 L620 252" marker-end="url(#ah)"/>')
    b.append(text(790, 214, "disagree", "tick mute"))
    b.append(box(470, 256, 300, "Shrink to a minimal repro.py", "node"))
    b.append(text(0, 12, "T = translate, rotate, mirror, renumber bodies, or run inside a batch", "lbl mute"))
    svg("fuzz-loop", w, h + 4, "".join(b), "Diagram of one metamorphic check")


# ---------------------------------------------------------------- graph intuition
def graphs():
    V = [(i, j) for i in range(4) for j in range(4)]
    def rook(u, v):
        return u != v and (u[0] == v[0] or u[1] == v[1])
    S = {(1, 0), (3, 0), (0, 1), (0, 3), (1, 1), (3, 3)}
    def shri(u, v):
        return ((v[0] - u[0]) % 4, (v[1] - u[1]) % 4) in S
    def edges(adj):
        return [(a, b) for a in range(16) for b in range(a + 1, 16) if adj(V[a], V[b])]
    E1, E2 = edges(rook), edges(shri)
    assert len(E1) == len(E2) == 48
    # Same parameters: every vertex 6 neighbours, adjacent pairs share 2, non-adjacent share 2.
    for E in (E1, E2):
        nb = [set() for _ in range(16)]
        for a, b in E:
            nb[a].add(b); nb[b].add(a)
        assert all(len(n) == 6 for n in nb)
        assert all(len(nb[a] & nb[b]) == 2 for a in range(16) for b in range(16) if a != b)

    def ring(E, cx, cy, r, dot):
        pos = [(cx + r * math.sin(2 * math.pi * k / 16), cy - r * math.cos(2 * math.pi * k / 16)) for k in range(16)]
        s = "".join(line(*pos[a], *pos[b], "edge") for a, b in E)
        s += "".join(f'<circle class="vtx" cx="{f(x)}" cy="{f(y)}" r="{dot}"/>' for x, y in pos)
        return s

    def pair(mini):
        w, h = (480, 260) if mini else (880, 470)
        r = 100 if mini else 178
        cy = h / 2 if mini else 210
        b = ring(E1, w * 0.25, cy, r, 3 if mini else 4.5) + ring(E2, w * 0.75, cy, r, 3 if mini else 4.5)
        if not mini:
            b += text(w * 0.25, h - 14, "4 × 4 rook’s graph", "lbl", "middle")
            b += text(w * 0.75, h - 14, "Shrikhande graph", "lbl", "middle")
        return b

    svg("graph-srg", 880, 470, pair(False),
        "The 4 by 4 rook's graph and the Shrikhande graph, drawn on the same circle of 16 vertices")
    svg("graph-srg-mini", 480, 260, pair(True), "Two strongly regular graphs")

    # Gut-mode YES rates (Qwen3-8B, thinking off), from the isomorphism pilot.
    rows = [("L0  one extra edge", 4, 4, 48), ("L1  one edge moved", 4, 7, 48),
            ("L2  double edge swap", 2, 4, 48), ("L3a  one cycle or two", 10, 15, 48),
            ("L3b  random regular", 6, 4, 48), ("L4  strongly regular", 0, 0, 24),
            ("Same text twice", 48, None, 48), ("Relabeled, same edge order", 6, None, 48),
            ("Relabeled, shuffled", 3, None, 48)]
    w, rh = 880, 38
    h = 50 + rh * len(rows) + 50
    a = Axes(0, 100, 0, 1, (330, 40, w - 30, h - 40))
    b = []
    for p in (0, 25, 50, 75, 100):
        b.append(line(a.X(p), 34, a.X(p), h - 52, "grid"))
        b.append(text(a.X(p), h - 32, f"{p}%", "tick", "middle"))
    for i, (name, yi, yn, n) in enumerate(rows):
        y = 52 + i * rh + (16 if i >= 6 else 0)
        code, _, desc = name.partition("  ")
        if desc:
            b.append(text(0, y + 4, code, "tick"))
            b.append(text(44, y + 4, desc, "lbl"))
        else:
            b.append(text(0, y + 4, name, "lbl"))
        pi = 100 * yi / n
        if yn is not None:
            pn = 100 * yn / n
            b.append(line(a.X(min(pi, pn)), y, a.X(max(pi, pn)), y, "ax"))
            b.append(f'<circle class="pt open" cx="{f(a.X(pn))}" cy="{f(y)}" r="5"/>')
        b.append(f'<circle class="pt" cx="{f(a.X(pi))}" cy="{f(y)}" r="5"/>')
    b.append(line(0, 52 + 6 * rh - 8, w, 52 + 6 * rh - 8, "grid"))
    b.append(f'<circle class="pt" cx="{a.L}" cy="14" r="5"/>' + text(a.L + 12, 18, "isomorphic pair", "tick"))
    b.append(f'<circle class="pt open" cx="{a.L + 170}" cy="14" r="5"/>' + text(a.L + 182, 18, "non-isomorphic pair", "tick"))
    b.append(text((a.L + a.R) / 2, h - 8, "How often the model answered “isomorphic”", "lbl", "middle"))
    svg("graph-gut", w, h, "".join(b),
        "Gut-mode Qwen3-8B says isomorphic at the same rate for isomorphic and non-isomorphic pairs, but always for identical text")


jwst()
kickflip()
fuzzer()
graphs()
# Full figures for the project pages; the "-mini" ones (hover previews on the home page) go in their own file.
OUT.parent.mkdir(parents=True, exist_ok=True)
for path, names in ((OUT, [k for k in FIGS if not k.endswith("-mini")]),
                    (OUT.with_name("previews.js"), [k for k in FIGS if k.endswith("-mini")])):
    path.write_text("// Generated by tools/make_figures.py. Do not edit by hand.\nwindow.FIGS = Object.assign(window.FIGS || {}, "
                    + json.dumps({k: FIGS[k] for k in names}, ensure_ascii=False) + ");\n")
    print("wrote", path.name, f"{path.stat().st_size / 1024:.0f} KB", names)
