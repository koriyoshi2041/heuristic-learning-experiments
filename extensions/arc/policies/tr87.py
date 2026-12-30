import numpy as np


def tiles(g, color, ymin, ymax):
    out = []
    for y, x in np.argwhere(g == color):
        if (
            y < ymin
            or y >= ymax
            or (x and g[y, x - 1] == color and not any((y, x - d) in out for d in [7]))
            or g[y - 1, x] == color
        ):
            continue
        if (
            g[y : y + 7, x : x + 7].shape == (7, 7)
            and np.isin(g[y : y + 7, x : x + 7], [color, 5]).all()
        ):
            out.append((int(y), int(x)))
    return {
        p: (g[p[0] + 1 : p[0] + 6, p[1] + 1 : p[1] + 6] == 5).tobytes() for p in out
    }


def spin(s, n):
    return np.rot90(np.frombuffer(s, bool).reshape(5, 5), n).tobytes()


def key(s):
    return min(spin(s, r) for r in range(4))


def chunks(d):
    return {
        (y, x): [
            key(d[y, w])
            for w in range(
                x, x + 7 * next(j for j in range(1, 10) if (y, x + 7 * j) not in d), 7
            )
        ]
        for y, x in d
        if (y, x - 7) not in d
    }


def read_board(g):
    top = {c: chunks(tiles(g, c, 0, 34)) for c in range(6, 16)}
    bottom = {c: tiles(g, c, 34, 63) for c in range(6, 16)}
    a, b = sorted((k for k, v in bottom.items() if v), key=lambda c: min(bottom[c]))
    spans = sorted((p, c, z) for c, vs in top.items() for p, z in vs.items())
    return (
        spans,
        a,
        b,
        list(map(key, bottom[a].values())),
        list(map(key, bottom[b].values())),
    )


def decode(g):
    spans, a, b, inp, out = read_board(g)
    rules = {}
    for (_, c, x), (_, d, y) in zip(spans[::2], spans[1::2]):
        rules.setdefault((c, d), []).append((x, y))

    def convert(src, rs):
        if not src:
            yield []
            return
        for f, t in rs:
            if src[: len(f)] == f:
                for tail in convert(src[len(f) :], rs):
                    yield t + tail

    def walk(c, src):
        if c == b:
            if len(src) == len(out):
                yield src
            return
        for (col, d), rs in rules.items():
            if col == c:
                for tar in convert(src, rs):
                    yield from walk(d, tar)

    return list(walk(a, inp))[:1], b


def assign(src, dst, indices, options):
    """Partition the two strings into pairs with the displayed widths."""
    if not indices:
        if not src and not dst:
            yield {}
        return
    for i in indices:
        j = i + 1
        f, t = len(options[i][0]), len(options[j][0])
        if src[:f] not in options[i] or dst[:t] not in options[j]:
            continue
        for sub in assign(src[f:], dst[t:], indices - {i}, options):
            yield {i: options[i].index(src[:f]), j: options[j].index(dst[:t]), **sub}


def infer(g):
    from itertools import permutations

    spans, a, b, src, dst = read_board(g)
    # Probe one selector of each colour. A forward cycle always restores it.
    menus = {}
    cursor = 0
    for i, ((y, x), c, z) in enumerate(spans):
        if c in menus:
            continue
        for _ in range(i - cursor):
            g = yield 4
        cursor = i
        seq = [z[0]]
        for _ in range(12):
            g = yield 1
            value = key((g[y + 1 : y + 6, x + 1 : x + 6] == 5).tobytes())
            if value == seq[0]:
                break
            seq.append(value)
        menus[c] = seq
    options = []
    for _, c, group in spans:
        m = menus[c]
        options.append(
            [[m[(m.index(v) + r) % len(m)] for v in group] for r in range(len(m))]
        )

    def plans():
        first = {i for i in range(0, len(spans), 2) if spans[i][1] == a}
        later = set(range(0, len(spans), 2)) - first
        if not later:
            yield from assign(src, dst, first, options)
            return
        mid = spans[1][1]
        vocab = sorted(set(dst))
        for values in permutations(menus[mid], len(vocab)):
            table = dict(zip(vocab, values))
            for left in assign(src, [table[v] for v in dst], first, options):
                for order in permutations(later):
                    pairs = dict(left)
                    for i, v in zip(order, vocab):
                        pairs[i] = options[i].index([table[v]])
                        pairs[i + 1] = options[i + 1].index([v])
                    yield pairs

    def actions(plan):
        path = []
        for d in range(len(spans)):
            i = (cursor + d) % len(spans)
            n = plan[i]
            m = len(options[i])
            if d:
                path.append(4)
            path += [1] * n if 2 * n < m else [2] * (m - n)
        while path and path[-1] == 4:
            path.pop()
        return path

    for a in min(map(actions, plans()), key=len, default=[]):
        yield a


def online(g, decoder=decode, shortcuts=True, inverse=True):
    if inverse and (g[:34] == 0).any():
        yield from infer(g)
        return
    tar, b = decoder(g)
    if None in tar:
        return
    out = sum(tar, [])
    around = {}
    if len(out) != len(tiles(g, b, 34, 63)):
        return
    for i, goal in enumerate(out):
        if i:
            g = yield 4

        def cell():
            return key(list(tiles(g, b, 34, 63).values())[i])

        for _ in range(12):
            u = cell()
            if u == key(goal):
                break
            v = u
            steps = 0
            while steps < 9 and v in around and v != key(goal):
                v = around[v]
                steps += 1
            a = 2 if shortcuts and v == key(goal) and steps > 3 else 1
            g = yield a
            if a == 1:
                around[u] = cell()
            else:
                around[cell()] = u
        else:
            return


def route(g):
    return online(g)
