"""Independent replay. Only consumes original ASCII, individual walk/push directions."""

from pathlib import Path
from statistics import median

D = dict(u=-10, d=10, l=-1, r=1)


def levels(part):
    paths = sorted(Path("data").glob(part + "*.txt"))
    for path in paths:
        for level in path.read_text().split(";")[1:]:
            idx, *rows = level.splitlines()
            board = "".join(rows)
            assert len(board) == 100
            yield f"{path.stem} / {idx.strip()}", board


def replay(board, actions):
    player = board.index("@")
    boxes = {i for i, x in enumerate(board) if x == "$"}
    targets = {i for i, x in enumerate(board) if x == "."}
    assert len(boxes) == len(targets) == 4
    yield player, boxes.copy(), targets
    for a in actions:
        delta = D[a.lower()]
        q = player + delta
        assert board[q] != "#"
        assert (q in boxes) == a.isupper()
        if q in boxes:
            dest = q + delta
            assert board[dest] != "#" and dest not in boxes
            boxes.remove(q)
            boxes.add(dest)
        player = q
        yield player, boxes.copy(), targets
    assert boxes == targets


def check(part, mode):
    levels_list = list(levels(part))
    lines = Path(f"logs/{part}{mode}.txt").read_text().splitlines()
    assert len(lines) == len(levels_list) == 3332
    expansions = []
    lengths = []
    for i, ((name, board), line) in enumerate(zip(levels_list, lines)):
        st, expanded, path = line.split()
        assert int(st) == i
        if path != "-":
            list(replay(board, path))
            expansions.append(int(expanded))
            lengths.append(len(path))
    return dict(
        puzzles=len(lines),
        solved=len(lengths),
        within300=sum(n < 300 for n in expansions),
        median_expanded=median(expansions),
        max_expanded=max(expansions),
        median_moves=median(lengths),
        max_moves=max(lengths),
        at_most_120_moves=sum(n <= 120 for n in lengths),
    )


if __name__ == "__main__":
    for variant in ("0", "1", "2", "3", "locked", "full"):
        print(variant, check("hard", variant))
