"""Compare any-step and final-step success on matched simulation starts.

From the repository root, run
python3 -B figures/reach_and_finish.py --out reach_and_finish.png

The color segments show mutually exclusive counts. The width of a segment
is its fraction of all starts for that task. The methods use identical seeds,
with initial observations checked by fingerprint or recorded values.
"""

from pathlib import Path
import argparse
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# Display name, record file, task, reference, revised, horizon.
TASKS = [
    ("Push a cup", "metaworld/scores.csv", "stick-push", "0", "1", 500),
    ("Pull a cup", "metaworld/scores.csv", "stick-pull", "0", "5", 500),
    ("Open a door", "adroit/door_holdout.csv", "Door", "hook", "feedback", 200),
    ("Move a ball", "adroit/relocate_final.csv", "Relocate", "feedback", "steady", 200),
    ("Push a block", "fetch/scores.csv", "push", "0", "3", 50),
    ("Slide a puck", "fetch/scores.csv", "slide", "1", "8", 50),
]


def paired(root, filename, task, baseline, revised, horizon):
    rows = [{}, {}]
    with (root / filename).open(newline="") as f:
        for r in csv.DictReader(f):
            method = r.get("mode", r.get("version"))
            if r["task"] != task or method not in (baseline, revised):
                continue
            k = (baseline, revised).index(method)
            seed = int(r["seed"])
            final = int(r.get("last", r["final"]))
            first = int(r["first"] or -1)
            ever = int(r.get("ever", first > 0))
            assert 0 <= final <= ever <= 1 and ever == (first > 0)
            assert int(r.get("steps", horizon)) == horizon and first <= horizon
            assert seed not in rows[k]
            rows[k][seed] = (
                r.get("initial", r.get("start")),
                final,
                ever - final,
                1 - ever,
            )
    old, new = rows
    assert (
        old
        and old.keys() == new.keys()
        and all(old[i][0] and old[i][0] == new[i][0] for i in old)
    )
    via = [s for s in old if old[s][2]]
    print(
        task,
        len(old),
        "starts | earlier only to final",
        sum(new[s][1] for s in via),
        "of",
        len(via),
        "| final losses",
        sum(old[s][1] and not new[s][1] for s in old),
    )
    return [tuple(map(sum, zip(*(row[1:] for row in part.values())))) for part in rows]


INK = "#142638"
COLORS = ["#145982", "#B74D1A", "#D6E0E6"]


def draw(data, out):
    matplotlib.rcParams.update(
        {"font.family": "DejaVu Sans", "font.size": 14, "pdf.fonttype": 42}
    )
    fig = plt.figure(figsize=(11.8, 6.48), facecolor="white")
    for x, w, label, color in [
        (0.062, 0.023, "Final-step success", COLORS[0]),
        (0.372, 0.023, "Earlier success only", COLORS[1]),
        (0.705, 0.023, "Never succeeded", COLORS[2]),
    ]:
        fig.add_artist(
            Rectangle((x, 0.924), w, 0.034, transform=fig.transFigure, fc=color, lw=0)
        )
        fig.text(x + w + 0.011, 0.941, label, va="center", color=INK, fontsize=14)
    for col, title in enumerate(["Reference controller", "Revised controller"]):
        ax = fig.add_axes([0.208 + 0.405 * col, 0.096, 0.339, 0.724])
        ax.set_xlim(0, 100)
        ax.set_ylim(len(data) - 0.50, -0.50)
        ax.set_axisbelow(True)
        ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
        ax.tick_params(axis="x", colors=INK, labelsize=12, length=0, pad=7)
        ax.set_yticks([])
        ax.spines[:].set_visible(False)
        ax.grid(axis="x", color="#CBD5DB", lw=0.72)
        ax.set_title(title, fontsize=15.8, fontweight="bold", color=INK, pad=10)
        for i, (label, pair) in enumerate(data):
            vec = pair[col]
            n = sum(vec)
            if col == 0:
                ax.text(-4, i, label, ha="right", va="center", color=INK, fontsize=14.5)
            left = 0
            for j, count in enumerate(vec):
                width = 100 * count / n
                if count:
                    ax.barh(
                        i,
                        width,
                        height=0.64,
                        left=left,
                        color=COLORS[j],
                        edgecolor="none",
                        zorder=2,
                    )
                    if width < 7:
                        ax.text(
                            left + width + 1.25,
                            i,
                            str(count),
                            ha="left",
                            va="center",
                            fontsize=13,
                            color=INK,
                            fontweight="bold",
                        )
                    else:
                        ax.text(
                            left + width / 2,
                            i,
                            str(count),
                            color="white" if j < 2 else INK,
                            ha="center",
                            va="center",
                            fontsize=13.5,
                            fontweight="bold",
                        )
                left += width
    fig.savefig(out, dpi=180, facecolor="white", metadata={"Creator": "Matplotlib"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data", type=Path, default=Path(__file__).resolve().parents[1] / "extensions"
    )
    parser.add_argument("--out", type=Path, default=Path("reach_and_finish.png"))
    args = parser.parse_args()
    rows = [(name, paired(args.data, *spec)) for name, *spec in TASKS]
    for name, pair in rows:
        print(name, pair)
    draw(rows, args.out)
