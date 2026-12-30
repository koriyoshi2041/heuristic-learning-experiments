"""Exhaustively check what can be kept in place at the turning point."""

from collections import deque
from verify import levels, replay, D, Path

_, board = list(levels("hard"))[236]
actions = Path("logs/hard3.txt").read_text().splitlines()[236].split()[2]
trace = list(replay(board, actions))


def reachable(step, min_count, freeze):
    p, boxes, targets = trace[step]
    start = (p, frozenset(boxes))
    queue = deque([start])
    seen = {start}
    while queue:
        p, b = queue.popleft()
        if b == targets:
            return True
        for d in D.values():
            x = p + d
            if board[x] == "#":
                continue
            moved = b
            if x in b:
                if (freeze and x in targets) or board[x + d] == "#" or x + d in b:
                    continue
                moved = (b - {x}) | {x + d}
                if len(moved & targets) < min_count:
                    continue
            k = x, moved
            if k not in seen:
                seen.add(k)
                queue.append(k)
    return False


if __name__ == "__main__":
    print("Solvable without ever moving a box off a target:", reachable(0, 0, True))
    for n in (3, 2, 1):
        print(
            "Solvable after move 36 with at least",
            n,
            "boxes kept on targets:",
            reachable(36, n, False),
        )
