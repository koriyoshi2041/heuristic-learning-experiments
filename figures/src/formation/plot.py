"""Regenerate formation.pdf and formation.png with Python, NumPy and Matplotlib."""

from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

P = Path(__file__).resolve().parent
with (P / "pairs.csv").open() as f:
    data = list(csv.DictReader(f))


def panel(source, rot="0"):
    rows = [r for r in data if r["set"] == source]
    xy = np.array([[float(r["dx"]), float(r["dy"])] for r in rows])
    assert np.allclose(np.square(xy).sum(1), 1.0)
    ang = np.degrees(np.arcsin(abs(xy).min(1)))
    score = np.array([int(r["B_" + rot]) - int(r["A_" + rot]) for r in rows])
    return ang, score


fit, y = panel("fit")
test, z = panel("archived_check")
assert len(fit) == 88 and len(test) == 64
# Refit only the archived winner. The candidate search was done upstream.
v = np.sin(np.radians(fit))
candidates = (np.sort(v)[1:] + np.sort(v)[:-1]) / 2


def loss(c):
    sides = [y[v <= c], y[v > c]]
    if min(map(len, sides)) < 0.2 * len(y):
        return np.inf
    return sum(((s - s.mean()) ** 2).sum() for s in sides)


cut = min(candidates, key=loss)
assert abs(cut - 0.52158533204461) < 1e-12
theta = np.degrees(np.arcsin(cut))
print("Learned split (degrees)", theta)


def summarize(x, d):
    parts = [d[x <= theta], d[x > theta]]
    print("Group counts and mean B minus A", [(len(g), float(g.mean())) for g in parts])
    return np.array([g.mean() for g in parts])


train = summarize(fit, y)
held = summarize(test, z)
rotations = ["0", "22.5", "45"]
new = []
for rotation in rotations:
    x, d = panel("confirmation", rotation)
    assert len(x) == 128 and (x <= 10).sum() == 67 and (x >= 35).sum() == 61
    new.append(summarize(x, d))
new = np.array(new)
assert np.allclose(held, [16.5348837209, -9.380952381])
assert np.allclose(
    new, [[22.53731, -9.54098], [16.41791, 16.08197], [-9.52239, 18.68852]]
)

ink = "#172837"
muted = ink
colors = ["#165D8E", "#B7471B"]
marks = ["o", "D"]
gray = "#A6B4BE"
line = "#D5DFE4"
mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "pdf.fonttype": 42,
        "font.size": 8.6,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": muted,
        "ytick.color": muted,
        "xtick.labelsize": 8.9,
        "ytick.labelsize": 8.9,
    }
)
fig = plt.figure(figsize=(6.74, 2.5))
a = fig.add_axes([0.080, 0.189, 0.4, 0.593])
b = fig.add_axes([0.563, 0.189, 0.431, 0.593])
for ax in (a, b):
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=3.1)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=line, lw=0.55)
    ax.axhline(0, color=muted, lw=0.85, zorder=1)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color(muted)
    ax.spines["bottom"].set_linewidth(0.7)
    ax.tick_params(axis="x", length=2.7)
fig.text(
    0.004, 0.985, "(a)  Angle cutoff", fontsize=10, weight="bold", va="top"
)
fig.text(
    0.525,
    0.985,
    "(b)  Rotation (n = 128)",
    fontsize=10,
    weight="bold",
    va="top",
)


def key(u, v, color, marker, label, size=4.6):
    fig.add_artist(
        Line2D(
            [u],
            [v],
            marker=marker,
            color=color,
            lw=0,
            ms=size,
            transform=fig.transFigure,
        )
    )
    fig.text(u + 0.014, v, label, fontsize=8.6, va="center")


key(0.088, 0.854, gray, "s", "Fit (88)", 3.4)
key(0.220, 0.854, ink, "o", "Held out (64)")
key(0.551, 0.854, colors[0], "o", "Near axis (0°–10°)")
key(0.779, 0.854, colors[1], "D", "Near diagonal (35°–45°)")
a.set_xlim(-0.85, 45.9)
a.set_ylim(-23, 39)
a.set_yticks([-20, -10, 0, 10, 20, 30])
a.set_xticks([0, 10, 20, theta, 45], ["0°", "10°", "20°", f"{theta:.2f}°", "45°"])
a.get_xticklabels()[3].set_weight("bold")
a.get_xticklabels()[3].set_color(ink)
a.axvline(theta, lw=1, ls=(0, (2.7, 2.0)), color=ink, zorder=1)
a.scatter(fit, y, marker="s", s=9.5, fc=gray, ec="white", lw=0.3, zorder=2)
a.scatter(test, z, marker="o", s=17, fc=ink, ec="white", lw=0.45, zorder=3)
for i, (left, right) in enumerate([(0, theta), (theta, 45)]):
    a.hlines(train[i], left, right, lw=2.15, color=colors[i], zorder=4)
a.set_ylabel("Steps on target, B − A", fontsize=8.9, labelpad=3)
a.set_xlabel("Job angle from the nearest axis", fontsize=8.9, labelpad=4)
b.set_xticks([0, 1, 2], ["0°", "22.5°", "45°"])
b.set_xlim(-0.55, 2.55)
b.set_ylim(-23, 39)
b.set_yticks([-20, -10, 0, 10, 20, 30])
b.set_xlabel("Rotation angle", fontsize=8.9, labelpad=4)
for i, c in enumerate(colors):
    for j, val in enumerate(new[:, i]):
        xx = j + (-0.23 if i == 0 else 0.23)
        b.plot([xx, xx], [0, val], lw=2.2, color=c, solid_capstyle="butt")
        b.plot(xx, val, marker=marks[i], color=c, ms=5.6, mec="white", mew=0.5)
        b.annotate(
            f"{val:+.2f}".replace("-", "−"),
            xy=(xx, val),
            xytext=(0, 5 if val > 0 else -5),
            textcoords="offset points",
            fontsize=8.5,
            weight="bold",
            ha="center",
            va="bottom" if val > 0 else "top",
            color=c,
            bbox=dict(pad=0.2, fc="white", ec="none"),
        )
for x0, x1, c in [(0.372, 0.387, colors[0]), (0.387, 0.402, colors[1])]:
    fig.add_artist(
        Line2D(
            [x0, x1],
            [0.854, 0.854],
            lw=2.15,
            color=c,
            solid_capstyle="butt",
            transform=fig.transFigure,
        )
    )
fig.text(0.41, 0.854, "Fitted mean", fontsize=8.6, va="center")
fig.savefig(P.parents[1] / "plates" / "formation.pdf", metadata={"CreationDate": None, "ModDate": None})
fig.savefig(P.parents[1] / "plates" / "formation.png", dpi=320)
