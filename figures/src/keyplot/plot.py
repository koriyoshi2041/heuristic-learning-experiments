"""Rebuild the cache lookup panels from the verified quantcache/keyplot.csv export."""

import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

P = Path(__file__).resolve().parent
PLATES = P.parents[1] / "plates"
font = "Arial"
B, O, T, G, D = "#164F7C", "#AC3814", "#00695F", "#172837", "#172837"
GRID = "#d7e2e9"
W = 6.65 * 72
mpl.rcParams.update(
    {
        "font.family": font,
        "font.size": 8.9,
        "font.weight": "normal",
        "text.color": D,
        "axes.labelcolor": D,
        "xtick.color": G,
        "ytick.color": G,
        "axes.linewidth": 0.5,
        "axes.edgecolor": G,
        "pdf.fonttype": 42,
        "pdf.use14corefonts": False,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "lines.solid_capstyle": "round",
        "lines.dash_capstyle": "butt",
        "axes.unicode_minus": True,
    }
)


def sheet(h):
    fig = plt.figure(figsize=(W / 72, h / 72), dpi=144)
    fig.H = h
    return fig


def text(f, x, y, s, size=8.5, color=D, ha="left", bold=False, **kw):
    return f.text(
        x / W,
        1 - y / f.H,
        s,
        fontsize=size,
        color=color,
        weight="bold" if bold else "normal",
        ha=ha,
        va="center",
        **kw,
    )


def segment(f, x, y, x1, y1, c=G, lw=0.5, ls="-", **kw):
    f.add_artist(
        Line2D(
            [x / W, x1 / W],
            [1 - y / f.H, 1 - y1 / f.H],
            color=c,
            lw=lw,
            ls=ls,
            transform=f.transFigure,
            **kw,
        )
    )


def key(f, x, y, label, c, marker=None, ls="-", lw=1.4, span=14, sz=8.9):
    segment(f, x, y, x + span, y, c, lw, ls, marker=marker, markevery=[], ms=3.4)
    if marker:
        segment(
            f,
            x + span / 2,
            y,
            x + span / 2,
            y,
            c,
            0,
            marker=marker,
            ms=3.5,
            mec=c,
            mfc="white" if c == O and ls != "-" else c,
        )
    text(f, x + span + 4, y, label, sz)


def signed(v):
    n = Decimal(str(v)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
    return f"{n:+.2f}".replace("-", "−")


with (P / "keyplot.csv").open() as source:
    data = list(csv.DictReader(source))
methods = [
    (r["label"], r["method"]) for r in data if r["run"] == "1" and r["panel"] == "b"
]
assert len(methods) == 4
totals = []
for k in ("I", "II"):
    total = 0
    for r in data[:4]:
        assert r["query"] == "0101"
        if not int(r["counted_" + k]):
            r["contribution_" + k] = None
            continue
        v = int(r["contribution_" + k])
        assert v == int(r["misses_A"]) - int(r["misses_B"])
        total += v
        r["contribution_" + k] = v
    totals.append(total)
assert totals == [101, -18]
assert [float(data[5][k]) for k in ("misses_A", "misses_B")] == [62.25, 30.875]
for r in data[6:]:
    r["run"] = int(r["run"])
    for k in ("saving", "lo", "hi"):
        r[k] = float(r[k])
    assert r["lo"] <= r["saving"] <= r["hi"]
    assert np.isclose(float(r["misses_full"]) - float(r["misses_method"]), r["saving"])
f = sheet(141)
text(f, 2, 7, "(a)  Input 0101", 9.4, bold=True)
text(f, 230, 7, "(b)  Misses saved per 128 requests", 9.4, bold=True)
text(f, 17, 23, "Flags", 9.0, G, "center")
text(f, 69, 23, "Misses", 9.0, G, "center")
text(f, 161, 23, "Matched A − B", 9.0, G, "center")
for x, x1 in ((3, 33), (43, 95), (108, 214)):
    segment(f, x, 30, x1, 30, GRID, 0.65)
cols = (17, 54, 84, 134, 187)
for x, s in zip(cols, ("p q r s", "A", "B", "Key I", "Key II")):
    text(f, x, 38, s, 8.6, D, "center", True)
segment(f, 2, 45, 214, 45, G, 0.5)
for j, r in enumerate(data[:4]):
    y = 54 + 15 * j
    text(f, cols[0], y, " ".join(r["input"]), 8.5, D, "center")
    for x, k in zip(cols[1:3], ("misses_A", "misses_B")):
        text(f, x, y, str(r[k]), 8.6, D, "center")
    for x, k in zip(cols[3:], ("I", "II")):
        q = r["contribution_" + k]
        txt = "—" if q is None else f"{q:+d}".replace("-", "−")
        text(
            f,
            x,
            y,
            txt,
            8.6,
            G if q is None else (B if q > 0 else O),
            "center",
            q is not None,
        )
segment(f, 2, 107, 214, 107, G, 0.5)
text(f, 4, 116, "Sum", 8.5, bold=True)
text(f, 4, 131, "Policy", 8.5, bold=True)
for x, v in zip(cols[3:], totals):
    text(
        f, x, 116, f"{v:+d}".replace("-", "−"), 8.8, B if v >= 0 else O, "center", True
    )
    text(f, x, 131, "B" if v >= 0 else "A", 8.8, B if v >= 0 else O, "center", True)
segment(f, 2, 139, 214, 139, GRID, 0.6)
key(f, 369, 23, "Run 1", B, "o", ls="none", span=8)
key(f, 423, 23, "Run 2", T, "s", ls="none", span=8)
start = 298
top = 32
span = 145
height = 92
ax = f.add_axes([start / W, 1 - (top + height) / f.H, span / W, height / f.H])
ax.set(xlim=(-6, 8.5), ylim=(-0.5, 3.5))
ax.set_xticks([-6, -4, -2, 0, 2, 4, 6, 8])
ax.set_yticks([])
ax.spines[["left", "top", "right"]].set_visible(False)
ax.grid(axis="x", color=GRID, lw=0.46)
ax.set_axisbelow(True)
ax.tick_params(axis="x", length=2.4, pad=2.7, width=0.55, labelsize=8.7)
ax.axvline(0, c=G, lw=0.82)
for j, (name, m) in enumerate(methods):
    y = top + (j + 0.5) * height / 4
    text(f, start - 5, y, name, 8.7, D, "right")
    for r in data:
        if r.get("method") != m:
            continue
        c, mk, off = (B, "o", -0.195) if r["run"] == 1 else (T, "s", 0.195)
        v = r["saving"]
        ax.errorbar(
            v,
            3 - j - off,
            xerr=np.array([[v - r["lo"]], [r["hi"] - v]]),
            color=c,
            lw=1.12,
            marker=mk,
            mfc=c,
            ms=4.1,
            ls="none",
            capsize=2.5,
            capthick=0.85,
        )
        text(f, 476, y + off * height / 4, signed(v), 8.7, c, "right", True)
f.savefig(PLATES / "keyplot.pdf", metadata={"CreationDate": None, "ModDate": None})
f.savefig(PLATES / "keyplot.png", dpi=320)
