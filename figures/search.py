"""Plot paired target counts from the release CSVs. Requires matplotlib."""
import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle


@dataclass(frozen=True)
class Panel:
    task: str
    target: str
    budget: str
    methods: tuple
    # Each pair is a single instance with its baseline and alternative score.
    pairs: tuple

    @property
    def totals(self):
        return tuple(map(sum, zip(*self.pairs)))


def load(root):
    def table(path):
        with (root / path).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def paired(rows, keys, method, names, success):
        pairs = defaultdict(dict)
        for row in rows:
            label = row[method]
            if label in names:
                instance = tuple(row[k] for k in keys)
                assert label not in pairs[instance]
                pairs[instance][label] = int(success(row))
        assert all(set(p) == set(names) for p in pairs.values())
        return tuple(tuple(p[label] for label in names) for p in pairs.values())

    # Use the deadlock-aware predecessor, not the Manhattan-distance baseline.
    boxes = table("supplement/boxoban.csv")
    assert len({(r["file"],r["level"]) for r in boxes}) == len(boxes)
    assert all(int(r[m+"_expanded"]) <= 300 for r in boxes for m in ("v2","v3"))
    box_pairs = tuple((int(r["v2_solved"]),int(r["v3_solved"])) for r in boxes)

    # Only the new random boards. Both contenders already have pattern tables.
    tiles = [r for r in table("extensions/puzzle15/scores.csv") if r["split"] == "286954"]
    assert all(int(r["expanded"]) <= 4_000_000 for r in tiles)
    tile_pairs = paired(tiles, ["id"], "mode", ["2","4"], lambda r: bool(r["steps"]))

    towers = table("extensions/blocks/scores.csv")
    assert all(int(r["work"]) <= 2500 for r in towers if r["name"] in {"anchored","order"})
    block_pairs = paired(towers, ["id"], "name", ["anchored","order"],
                         lambda r: int(r["win"]) and int(r["macros"]) == int(r["opt"]))

    jobs = table("supplement/mapf.csv")
    assert all(int(r["expanded"]) <= 240_000 and int(r["attempts"]) <= 4 for r in jobs)
    job_pairs = paired(jobs, ["map","scen","id","n"], "method", ["s_repair","risk"],
                       lambda r: int(r["first"]))

    # Six intermediate noise levels by 16 graph seeds. The endpoints are separate controls.
    graphs = [r for r in table("extensions/cliques/test.csv") if 0 < float(r["q"]) < 1]
    assert {float(r["q"]) for r in graphs} == {.06,.10,.15,.20,.35,.70}
    assert len({r["name"] for r in graphs}) == 16
    clique_pairs = paired(graphs, ["name","q","graph","seed"], "mode", ["10","11"],
                          lambda r: int(r["planted"]))

    packs = table("supplement/packing.csv")
    assert len({r["name"] for r in packs}) == len(packs)
    assert all(int(r[m]) >= int(r["volume"]) for r in packs for m in ("pairs","repair"))
    pack_pairs = tuple(tuple(int(r[m]) == int(r["volume"]) for m in ("pairs","repair")) for r in packs)

    panels = [
        Panel("Boxoban Hard", "Levels solved", "300 expansions",
              ("Deadlock\nchecks", "Also track\nreachable sides"), box_pairs),
        Panel("15-puzzle", "Boards solved", "4 million expansions",
              ("One grouping\nof tiles", "Three groupings\nof tiles"), tile_pairs),
        Panel("Blocks World", "Shortest plans", "2,500 expansions",
              ("Count blocks\nto move", "Include forced\nextra moves"), block_pairs),
        Panel("Multi-agent paths", "First-pass solutions", "240,000 expansions",
              ("Shortest\nroute first", "At-risk\nroutes first"), job_pairs),
        Panel("Planted clique", "Exact recoveries", "180 ms CPU",
              ("Search the\nshortlist", "Add common\nneighbors"), clique_pairs),
        Panel("Bin packing", "Volume bound reached", "85 ms CPU",
              ("Match\npairs", "Repack or\nmatch triples"), pack_pairs),
    ]
    expected = [(3332,2304,2713),(100,88,98),(88,73,88),
                (96,76,89),(96,52,78),(128,45,118)]
    for p, target in zip(panels,expected):
        assert all(a in (0,1) and b in (0,1) for a,b in p.pairs)
        assert (len(p.pairs), *p.totals) == target
        gains = sum(b and not a for a,b in p.pairs)
        losses = sum(a and not b for a,b in p.pairs)
        print(p.task, p.totals, "of", len(p.pairs), "gained",gains,"lost",losses)
    return panels


def draw(panels, path, dpi=200):
    ink = "#162735"
    colors = ["#d7e5ee","#9cdbcd"]
    caps = ["#40627D","#00735e"]
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    face = next(f for f in ("Arial","Liberation Sans","DejaVu Sans") if f in fonts)
    mpl.rcParams.update({"font.family":face,"text.color":ink})
    width,height = 720,910
    fig = plt.figure(figsize=(width/72,height/72), dpi=dpi, facecolor="white")
    ax = fig.add_axes([0,0,1,1],xlim=(0,width),ylim=(height,0))
    ax.axis("off")

    def label(x,y,s,size,bold=False,color=ink):
        return ax.text(x,y,s,ha="center",va="center",fontsize=size,linespacing=1.04,
                       fontweight="bold" if bold else "normal",color=color)
    for i,p in enumerate(panels):
        r,c = divmod(i,2)
        x,y = 184+352*c,12+297*r
        label(x,y+15,p.task,24,True)
        label(x,y+44,p.budget,20)
        ceiling,bottom = y+97,y+222
        total = len(p.pairs)
        ax.plot([x-145,x+145],[bottom]*2,color=ink,lw=1.15)
        for k,(method,count) in enumerate(zip(p.methods,p.totals)):
            center = x+(-78 if k==0 else 78)
            bar = (bottom-ceiling)*count/total
            ax.add_patch(Rectangle((center-49,bottom-bar),98,bar,facecolor=colors[k],lw=0))
            ax.plot([center-49,center+49],[bottom-bar]*2,color=caps[k],lw=3.0,solid_capstyle="butt")
            label(center,bottom-bar+21,f"{count:,}",26,True)
            label(center,bottom+31,method,19)
        label(x,y+72,f"{p.target} (n = {total:,})",18)
    fig.savefig(path, dpi=dpi, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    cli.add_argument("--out",type=Path,default=Path("search.png"))
    cli.add_argument("--dpi",type=int,default=200)
    args=cli.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    draw(load(args.root),args.out,args.dpi)
