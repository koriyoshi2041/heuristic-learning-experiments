"""Rebuild the paired success-rate plot from the verified rates table."""

import csv
from statistics import mean
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
PLATES = HERE.parents[1] / "plates"
CONTROLS = {"base": "Unedited", "reference": "Tuned fixed"}
FEEDBACK = {
    "S": ("Outcome",),
    "T": ("Outcome", "+ trajectory"),
    "H": ("Outcome", "+ trajectory", "+ mechanism"),
}


def read_rates():
    groups = {k: [] for k in FEEDBACK}
    rates = {}
    with (HERE / "rates.csv").open() as f:
        for row in csv.DictReader(f):
            w, r = row["author"], int(row["round"])
            if r == 1:
                groups[row["group"]].append((int(row["block"]), w))
            for k in ("test", "original"):
                rates[w, r, k] = float(row[k])
    for arm, pairs in groups.items():
        assert len(pairs) == 6
        for r in (1, 2):
            for k in ("test", "original"):
                rates[arm, r, k] = mean(rates[w, r, k] for _, w in pairs)
    return groups, rates


# Positions and typography in points at the printed width.
WIDTH, HEIGHT = 6.65 * 72, 318
INK, MUTED, GRID, PALE = "#162735", "#365060", "#DCE4E8", "#EFF5F8"
BLUE, GREEN = "#185988", "#00695F"
PITCH = 12
LEFT = {"test": 126, "original": 308}
SPAN = 141
Y0 = 45


def draw(groups, rates):
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
            "font.size": 9.0,
            "pdf.fonttype": 42,
        }
    )
    fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    ax.set_axis_off()

    def label(x, y, text, *, align="left", color=INK, bold=False, size=9.0):
        ax.text(
            x,
            y,
            text,
            color=color,
            ha=align,
            va="center",
            fontsize=size,
            fontweight="bold" if bold else "normal",
            zorder=5,
        )

    def line(x1, y1, x2, y2, color=GRID, lw=0.55, layer=1):
        ax.plot([x1, x2], [y1, y2], lw=lw, color=color, zorder=layer)

    def point(x, y, kind):
        marker, size, fill, edge, sw = {
            "first": ("o", 5.1, "white", BLUE, 1),
            "final": ("o", 4.8, GREEN, "white", 0.48),
            "tie": ("o", 6.5, "white", BLUE, 0.95),
            "inner": ("o", 3.5, GREEN, GREEN, 0),
            "fixed": ("D", 4.8, INK, "white", 0.4),
        }[kind]
        ax.plot(
            x,
            y,
            marker=marker,
            ms=size,
            mfc=fill,
            mec=edge,
            mew=sw,
            linestyle="none",
            zorder=4,
        )
        if kind == "tie":
            point(x, y, "inner")

    def pair(name, y, summary=False):
        for split, left in LEFT.items():
            a, b = [rates[name, r, split] for r in (1, 2)]
            x1, x2 = (left + SPAN * v / 100 for v in (a, b))
            if abs(a - b) < 1e-8:
                point(x1, y, "tie")
            else:
                # Keep the horizontal coordinate exact even on near ties.
                offset = 2.42 if abs(x1 - x2) < 5.5 else 0.0
                line(x1, y - offset, x2, y + offset, MUTED, 1.05, 3)
                point(x1, y - offset, "first")
                point(x2, y + offset, "final")

            if summary:
                label(x1 - 6, y, f"{a:.2f}", align="right", color=BLUE, bold=True)
                label(x2 + 6, y, f"{b:.2f}", align="left", color=GREEN, bold=True)

    label(1, 7, "Success rate (%)", bold=True, size=10)
    for x, kind, desc in [
        (126, "first", "First edit"),
        (244, "final", "Second edit"),
        (376, "fixed", "Fixed controller"),
    ]:
        point(x, 7, kind)
        label(x + 7, 7, desc, bold=True)
    label(1, 31, "Feedback", bold=True)
    label(83, 31, "ID", align="center", bold=True)
    for (split, left), name in zip(
        LEFT.items(), ["(a)  New tables", "(b)  Original table"]
    ):
        label(left + SPAN / 2, 19, name, align="center", bold=True, size=9.7)
        for v in range(0, 101, 25):
            x = left + SPAN * v / 100
            line(x, Y0 - 6, x, Y0 + 22 * PITCH + 6)
            label(x, 31, str(v), align="center")
    for i, (arm, pairs) in enumerate(groups.items()):
        y = Y0 + 7 * i * PITCH
        line(1, y - 6, WIDTH - 1, y - 6, "#B9C8D1")
        center = y + 2.5 * PITCH
        words = FEEDBACK[arm]
        for j, word in enumerate(words):
            label(1, center + 12 * (j - (len(words) - 1) / 2), word)
        for j, (_, writer) in enumerate(pairs):
            yy = y + PITCH * j
            if j:
                for left in LEFT.values():
                    line(left - 5, yy - 6, left + SPAN + 5, yy - 6, "#E9EFF3", 0.4)
            label(83, yy, writer, align="center")
            pair(writer, yy)
        yy = y + 6 * PITCH
        ax.axhspan(yy - 6, yy + 6, color=PALE, lw=0, zorder=0)
        label(83, yy, "Mean", bold=True, align="center")
        pair(arm, yy, summary=True)
    line(1, Y0 + 20.5 * PITCH, WIDTH - 1, Y0 + 20.5 * PITCH, "#B9C8D1")
    for i, (k, desc) in enumerate(CONTROLS.items()):
        y = Y0 + (21 + i) * PITCH
        label(1, y, desc)
        for split, left in LEFT.items():
            v = rates[k, 0, split]
            x = left + SPAN * v / 100
            point(x, y, "fixed")
            label(x + 6, y, f"{v:.1f}", bold=True)
    fig.savefig(
        PLATES / "authors.pdf", metadata={"CreationDate": None, "ModDate": None}
    )
    fig.savefig(PLATES / "authors.png", dpi=320)
    plt.close(fig)


if __name__ == "__main__":
    draw(*read_rates())
