"""Recompute choices and draw the figure from panel.csv using NumPy and Matplotlib."""

from pathlib import Path
import csv

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parent
PLATES = ROOT.parents[1] / "plates"
with (ROOT / "panel.csv").open() as f:
    rows = list(csv.DictReader(f))

assert [row["set"] for row in rows] == [str(i // 4 + 1) for i in range(128)] + [
    "test"
] * 128
dx, dy, a, b = np.array([[float(r[k]) for k in ("dx", "dy", "A", "B")] for r in rows]).T
assert np.allclose(dx**2 + dy**2, 1)
assert 0 <= min(a.min(), b.min()) <= max(a.max(), b.max()) <= 50
angles = np.arctan2(dy, dx)
assert np.all(np.abs((np.degrees(angles) + 22.5) % 45 - 22.5) <= 10)
# 0 and 1 are the labels for A and B. B also marks the near-axis group.
old = (np.minimum(abs(dx), abs(dy)) <= 0.52158533204461).astype(int)
d = b - a
test = old[128:]
truth = d[128:]
datasets = d[:128].reshape(32, 4)
training_groups = old[:128].reshape(32, 4)
pooled = (datasets.sum(axis=1) >= 0).astype(int)
by_old = np.array(
    [((datasets * (training_groups == c)).sum(axis=1) >= 0).astype(int) for c in [0, 1]]
)
winners = np.array(
    [
        [
            (truth[test == c] < 0).sum(),
            (truth[test == c] > 0).sum(),
            (truth[test == c] == 0).sum(),
        ]
        for c in [0, 1]
    ]
)
assert winners.tolist() == [[0, 54, 7], [56, 7, 4]]
assert [np.bincount(v).tolist() for v in (pooled, by_old[1], by_old[0])] == [
    [11, 21],
    [27, 5],
    [1, 31],
]
# A learner adopting one old or inverted policy as a whole uses all four pairs to decide.
keep = ((2 * training_groups - 1) * datasets).sum(axis=1) >= 0
policies = [
    test,
    pooled[:, None],
    by_old[test].T,
    np.where(keep[:, None], test, 1 - test),
]
scores = [(a[128:] + truth * choices).mean() for choices in policies]
assert np.allclose(scores[:3], [15.140625, 22.69873046875, 27.97412109375])
assert round(scores[3], 2) == 28.60
print("A/B/tied in B and A groups", winners[::-1].tolist())
print("Mean steps, old / pooled / grouped / keep or invert", scores)
print("Grouped advantage", scores[2] - scores[1])

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "pdf.fonttype": 42,
        "font.size": 8.6,
        "pdf.compression": 9,
    }
)
ink = "#172837"
muted = ink
line = "#C3D0D7"
colors = ["#005E56", "#3F285B"]
W = 6.65 * 72
H = 103
fig = plt.figure(figsize=(W / 72, H / 72))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0))
ax.axis("off")


def label(x, y, text, size=8.6, bold=False, color=ink, align="left"):
    ax.text(
        x,
        y,
        text,
        ha=align,
        va="center",
        color=color,
        fontsize=size,
        weight="bold" if bold else "normal",
    )


def rule(x1, y1, x2, y2, c=line, lw=0.6):
    ax.plot([x1, x2], [y1, y2], color=c, lw=lw, solid_capstyle="butt", zorder=0)


def spokes(x, y, theta):
    # Unit vectors encode the direction, not the distance, of every evaluation job.
    r = 15.6
    ax.add_patch(Circle((x, y), r, facecolor="#FBFCFD", edgecolor=line, lw=0.55))
    for rad in (0, np.pi / 2):
        vx, vy = (r + 1) * np.cos(rad), (r + 1) * np.sin(rad)
        ax.plot([x - vx, x + vx], [y - vy, y + vy], lw=0.5, c="#BACAD1")
    for rad in theta:
        ax.plot(
            [x, x + r * np.cos(rad)],
            [y, y - r * np.sin(rad)],
            c="#245674",
            lw=0.6,
            alpha=0.72,
        )
    ax.add_patch(
        Circle((x, y), 1.65, facecolor=ink, edgecolor="white", lw=0.65, zorder=4)
    )


xbar, wbar = 131, 155
left, right = 314, 465
rows_y = [35, 74]
order = [1, 0]  # old B, old A
neutral = "#CFDBE0"
a_color, b_color = "#007F73", "#483562"
label(1, 6, "(a)", 10, True)
for x, t in [(39, "Old push"), (74, "0°"), (112, "45°")]:
    label(x, 6, t, 9, True, align="center")
for x, c, t in [
    (151, a_color, "A wins"),
    (204, neutral, "Tie"),
    (242, b_color, "B wins"),
]:
    ax.add_patch(Rectangle((x, 2.7), 6.6, 6.6, facecolor=c, edgecolor="none"))
    label(x + 10, 6, t, 9, True)
label(299, 6, "(b)", 10, True)
label(322, 6, "Choice of A", 9, True)
ax.scatter([393], [6], s=37, facecolors=a_color, edgecolors="none")
label(402, 6, "Grouped", 9, True)
rule(0, 15, 286, 15)
rule(299, 15, W, 15)
for j, c in enumerate(order):
    y = rows_y[j]
    theta = angles[128:][test == c]
    label(38, y - 5, "AB"[c], 11, True, colors[c], "center")
    label(38, y + 6, f"n = {len(theta)}", 8.6, False, muted, "center")
    spokes(74, y, theta)
    spokes(112, y, theta + np.pi / 4)
    x = xbar + 5
    for m, face in [(0, a_color), (2, neutral), (1, b_color)]:
        count = winners[c, m]
        if count == 0:
            continue
        width = (wbar - 5) * count / len(theta)
        ax.add_patch(
            Rectangle((x, y - 8), width, 16, facecolor=face, edgecolor="white", lw=0.55)
        )
        label(
            x + width / 2,
            y,
            str(count),
            9.2,
            True,
            ink if m == 2 else "white",
            "center",
        )
        x += width
    assert np.isclose(x, xbar + wbar)


def point(n):
    return left + (right - left) * n / len(pooled)


n_pool = int((pooled == 0).sum())
ref = point(n_pool)
for n in [0, 16, 32]:
    x = point(n)
    rule(x, 20, x, 88, "#D5E0E4")
    label(x, 97, f"{n/32:.0%}", 8.8, color=muted, align="center")
ax.plot([ref, ref], [19, 88], ls=(0, (3, 2)), c=muted, lw=1.1, zorder=1)
for c, y in zip(order, rows_y):
    n = int((by_old[c] == 0).sum())
    x = point(n)
    rule(ref, y, x, y, a_color, 1.45)
    ax.scatter([x], [y], s=61, facecolors=a_color, edgecolors="white", lw=0.8, zorder=3)
    ax.text(
        x,
        y - 10,
        f"{n}/32",
        fontsize=9.6,
        weight="bold",
        color=colors[0],
        ha="center",
        va="center",
        bbox=dict(facecolor="white", edgecolor="none", pad=0.4),
    )
ax.text(
    ref,
    54.5,
    f"Pooled  {n_pool}/32",
    fontsize=9.1,
    weight="bold",
    color=muted,
    ha="center",
    va="center",
    bbox=dict(facecolor="white", edgecolor="none", pad=1.1),
)
rule(left, 88, right, 88, muted, 0.7)
fig.savefig(PLATES / "reusepush.pdf", metadata={"CreationDate": None, "ModDate": None})
fig.savefig(PLATES / "reusepush.png", dpi=320)
