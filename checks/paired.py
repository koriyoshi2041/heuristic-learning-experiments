"""Check paired measurements against the paper, offline. Python 3.10+.

Uses only released CSVs. No training, simulation, model calls or file writes.
The checks cover recorded actions, outcome pairing, counts and point estimates.
They do not reconstruct the original controllers, assignments or trial selection.
"""

import csv
import itertools
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

DATA = Path(__file__).resolve().parents[1] / "data"


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {actual!r}")


def rows(name):
    with (DATA / name).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"{name} line {line}: wrong number of fields")
            yield row


def unique(records, keys, label):
    result = {}
    for row in records:
        key = tuple(row[k] for k in keys)
        if key in result:
            raise ValueError(f"{label}: duplicate {keys} = {key}")
        result[key] = row
    return result


def bit(row, field, label):
    if row[field] not in ("0", "1"):
        raise ValueError(f"{label}: invalid binary {field}={row[field]!r}")
    return int(row[field])


def shot(row, method, label):
    return bit(row, "ST"[bit(row, method, label)], label)


def tables(n):
    return {f"{g}{j:02}" for g in "LHMD" for j in range(1, n + 1)}


def questions():
    probes = unique(rows("O/trials.csv"), ["table"], "O/trials.csv")
    check("O table IDs", set(probes), {(t,) for t in tables(16)})
    routes = unique(rows("O/routes.csv"), ["method", "message"], "O/routes.csv")
    binary = ("pair", "win", "shared", "onlyT", "alt_win", "alt_pair")
    check("O routes", set(routes), {(m, str(k)) for m in binary
                                    for k in range(2 if m == "onlyT" else 4)})
    for key, r in routes.items():
        check(f"O route {key}", len(r["actions"]), 80)
        check(f"O route {key} unknown action", set(r["actions"]) - set("ST"), set())
    jobs = unique(rows("O/jobs.csv"), ["table", "job"], "O/jobs.csv")
    check("O jobs", len(jobs), 6144)
    fees = {"pooled": 0, "onlyT": 1}
    totals, subset, codes = Counter(), Counter(), Counter()
    best = defaultdict(lambda: [0, 0])
    seen = {}
    uncharged = achievable = 0
    for (table,), p in probes.items():
        def message(s, t, prefix=""):
            ds, dt = (float(p[prefix + a + "_m"]) for a in "ST")
            check(f"O {table} distances", 0 <= ds < math.inf and 0 <= dt < math.inf, True)
            return 2 * int(ds < s) + int(dt < t)

        code = dict(pair=message(.10, .085), win=message(.05, .05),
                    shared=message(.085, .085), alt_win=message(.05, .05, "alt_"),
                    alt_pair=message(.09, .035, "alt_"))
        code["onlyT"] = code["pair"] % 2
        codes[code["win"]] += 1
        for i in range(1, 97):
            r = jobs[table, str(i)]
            label = f"O {table} job {i}"
            grid = int(r["grid"])
            check(label + " grid", 0 <= grid < 80, True)
            scores = [bit(r, a, label) for a in "ST"]
            achievable += max(scores)
            if i <= 94:
                cell = best[code["win"], grid]
                for a in (0, 1):
                    cell[a] += scores[a]
            for method in (*binary, "pooled", "guard", "radius", "along", "plane"):
                a = bit(r, method, label)
                key = (method, None if method == "pooled" else table, grid)
                check(f"{label} {method} repeated cell", a, seen.setdefault(key, a))
                if method in code:
                    route = routes[method, str(code[method])]["actions"]
                    check(f"{label} {method} route", "ST"[a], route[grid])
                if method == "pair":
                    uncharged += scores[a]
                if i <= 96 - fees.get(method, 2):
                    totals[method] += scores[a]
                    if code["win"] == 0:
                        subset[method] += scores[a]
    check("O delivered hits by method", dict(totals),
          dict(pair=4363, win=4113, shared=4333, pooled=4087, plane=4439,
               onlyT=4296, guard=4276, radius=4434, along=4438, alt_win=4280, alt_pair=4316))
    check("O double misses", codes[0], 58)
    order = ["pooled", "win", "shared", "pair", "plane"]
    check("O delivered hits on double misses", [subset[m] for m in order],
          [3698, 3629, 3853, 3888, 3955])
    check("O common starts", (uncharged, achievable), (4452, 4672))
    ceilings = [sum(max(v) for (c, _), v in best.items() if all_tables or c == 0)
                for all_tables in (True, False)]
    check("O retrospective success-bit ceilings", ceilings, [4150, 3660])
    print("O/jobs.csv + routes.csv + trials.csv | 64 tables x 96 slots")
    print("  Paid hits:", "  ".join(f"{m}={totals[m]}" for m in order))
    print(f"  Two misses on {codes[0]} tables: pair {subset['pair']} vs success {subset['win']}")
    print(f"  All starts before charging two trials: pair {uncharged}, best of S/T {achievable}")


def calibration(panel):
    groups = defaultdict(list)
    records = list(rows(f"{panel}/per_start.csv"))
    unique(records, ["start"], panel)
    unique(records, ["seed"], panel)
    for r in records:
        groups[r["table"]].append(r)
    check(panel + " table IDs", set(groups), tables(6 if panel == "W" else 4))
    summary = unique(rows(f"{panel}/per_table.csv"), ["table", "method"], panel)
    fees = {"fixed": 0, "guard": 8 if panel == "W" else 2}
    if panel == "J":
        fees["four"] = 8
    free, delivered = Counter(), Counter()
    conditional = Counter()
    angle = 0
    for t, jobs in groups.items():
        label = f"{panel} {t}"
        check(label + " starts", len(jobs), 96)
        seeds = [int(r["seed"]) for r in jobs]
        check(label + " order by seed", seeds == sorted(seeds), True)
        for r in jobs:
            check(label + " fixed angle", bit(r, "fixed", label), int(float(r["a"]) <= .38))
            if r["S"] != r["T"]:
                wanted = "S" if r["S"] == "1" else "T"
                conditional[wanted] += 1
                conditional[wanted + "_correct"] += shot(r, "guard", label)
        for m, fee in fees.items():
            success = [shot(r, m, label) for r in jobs]
            paid = sum(success[:96-fee])
            row = summary[t, m]
            check(label + " " + m + " wins", sum(success), int(row["wins"]))
            if panel == "J":
                check(label + " " + m + " delivered", (fee, paid),
                      (int(row["cost"]), int(row["output"])))
            free[m] += sum(success)
            delivered[m] += paid
        if panel == "J":
            # Reassign the same number of single strikes on the paid 94 starts.
            n = sum(r["guard"] == "0" for r in jobs[:94])
            angle += sum(int(r["S" if j < n else "T"])
                         for j, r in enumerate(sorted(jobs[:94], key=lambda r: -float(r["a"]))))
    if panel == "J":
        check("J free / charged / angle", (dict(free), dict(delivered), angle),
              (dict(fixed=917, guard=1004, four=1013), dict(fixed=917, guard=984, four=926), 935))
        target = (203, 236, 375, 409)
    else:
        check("W free / charged", (dict(free), dict(delivered)),
              (dict(fixed=1538, guard=1682), dict(fixed=1538, guard=1544)))
        target = (322, 382, 647, 674)
    check(panel + " unique winners", tuple(conditional[k] for k in
          ("S_correct", "S", "T_correct", "T")), target)
    print(f"{panel}/per_start.csv + per_table.csv | {len(groups)} tables x 96 slots")
    print(f"  All 96 jobs: {dict(free)}. After trial costs: {dict(delivered)}")
    print(f"  Correct when only one succeeds: S {target[0]}/{target[1]}, T {target[2]}/{target[3]}")

def pushing():
    # Frozen sector parameters from the old four-cycle regression (degrees).
    center, width = 44.94739393124055, 14.404150354784369
    streams = unique(rows("F/streams.csv"), ["station", "offset"], "F streams")
    check("F streams", len(streams), 32 * 8)
    all_jobs, held, gains = [], [], defaultdict(list)
    for s in range(32):
        jobs = list(rows(f"F/raw/{s:02}.csv"))
        check(f"F station {s} jobs", len(jobs), 128)
        check(f"F station {s} IDs", {int(r["station"]) for r in jobs}, {s})
        all_jobs.extend(jobs)
        later = jobs[64:]
        held.extend(later)
        groups = defaultdict(list)
        for i, r in enumerate(jobs):
            for a in "ABC":
                check(f"F station {s} job {i} {a}", 0 <= int(r[a]) <= 50, True)
                bit(r, a + "f", f"F station {s} job {i}")
            if i >= 64:
                deg = math.degrees(math.atan2(float(r["dy"]), float(r["dx"])))
                labels = [abs((deg - center - j * 90 / 32 + 45) % 90 - 45) < width
                          for j in range(32)]
                groups[labels[0], sum(labels)].append(i-64)
        for off in range(0, 64, 8):
            z = streams[str(s), str(off)]
            label = f"F station {s} offset {off}"
            policy = z["policy"]
            for key in ("policy", "restricted", "smooth", "smoothC"):
                check(label + " " + key, len(z[key]), 64)
                check(label + " " + key, set(z[key]) <= set("ABC" if key == "smoothC" else "AB"), True)

            def replay(actions, suffix=""):
                return mean(int(r[a+suffix]) for r, a in zip(later, actions))

            def paid(initial, actions):
                early = mean(int(r[a]) for r, a in zip(jobs[off:off+8], initial))
                return (early + 2 * replay(actions)) / 3

            matched = 0
            for indices in groups.values():
                p = mean(policy[i] == "A" for i in indices)
                matched += sum(p * int(later[i]["A"]) + (1-p) * int(later[i]["B"]) for i in indices)
            matched /= 64
            fixed = paid("C"*8, "C"*64)
            adaptive = paid("C"*8, z["smoothC"])
            stats = dict(observed=replay(policy), matched=matched, gain_matched=replay(policy)-matched,
                         regroup24=paid("BA"*4, policy), restricted24=paid("BA"*4, z["restricted"]),
                         smooth24=paid("BA"*4, z["smooth"]), fixedB24=paid("B"*8, "B"*64),
                         fixedC24=fixed, smoothC24=adaptive, adaptC_gain24=adaptive-fixed,
                         adaptC_end_pp24=200/3*(replay(z["smoothC"], "f")-replay("C"*64, "f")))
            for k, val in stats.items():
                if not math.isclose(val, float(z[k]), abs_tol=1e-9):
                    raise ValueError(f"{label} {k}: replay {val}, record {z[k]}")
                gains[k].append(val)
    for key in ("start", "seed"):
        unique(all_jobs, [key], "F")
    def bound(options):
        return mean(max(int(r[k]) for k in options) for r in held)
    better = sum(max(int(r["A"]), int(r["B"])) > int(r["C"]) for r in held)
    check("F oracle", (better, bound("C"), bound("AB"), bound("ABC")),
          (604, 26.04345703125, 26.04638671875, 28.521484375))
    results = unique(rows("F/results.csv"), ["metric"], "F results")
    for k, seq in gains.items():
        stations = [mean(seq[i:i+8]) for i in range(0, 256, 8)]
        ref = results[k,]
        check("F " + k, round(mean(stations), 9), round(float(ref["mean"]), 9))
        check("F " + k + " positive", sum(v > 1e-10 for v in stations), int(ref["positive"]))
    print("F/raw/00..31.csv + streams.csv + results.csv | 32 stations, 8 prefixes each")
    print(f"  {len(held)} held-out jobs, A or B beats C on {better}. C {bound('C'):.3f}, best A/B {bound('AB'):.3f}")
    print(f"  Paired reassignment gain {mean(gains['gain_matched']):.3f} steps, "
          f"C then adapt vs fixed C {mean(gains['adaptC_gain24']):+.3f} steps, "
          f"{mean(gains['adaptC_end_pp24']):+.3f} pp handoff")


def authors():
    assignment = unique(rows("Z/assignment.csv"), ["block", "arm"], "Z assignments")
    check("Z blocks", set(assignment), {(str(b), a) for b in range(1, 7) for a in "STH"})
    writers = unique(assignment.values(), ["writer"], "Z writers")
    scores = defaultdict(dict)
    for r in rows("Z/scores.csv"):
        key = (r["writer"], int(r["round"]), r["split"])
        job = (r["table"], r["seed"], r["start"])
        check(f"Z {key} duplicate {job}", job in scores[key], False)
        value = bit(r, "win", "Z")
        check(f"Z {key} {job} threshold", value, int(float(r["dist"]) < .05))
        scores[key][job] = value
    check("Z score groups", len(scores), 76)
    for split, n, target in (("test", 240, [23, 762, 1190, 1369, 1051, 1286]),
                             ("original", 72, [246, 364, 276, 365, 287, 311])):
        baseline = scores["base", 0, split]
        check("Z " + split + " starts", len(baseline), n)
        check("Z " + split + " unique starts", len({job[2] for job in baseline}), n)
        check("Z " + split + " tables", sorted(Counter(job[0] for job in baseline).values()),
              [24]*10 if split == "test" else [72])
        reference = scores["reference", 0, split]
        check("Z reference panel", reference.keys() == baseline.keys(), True)
        check("Z " + split + " fixed scores", (sum(baseline.values()), sum(reference.values())),
              (47, 222) if split == "test" else (61, 61))
        by_arm = defaultdict(dict)
        changes = Counter()
        for (name,), row in writers.items():
            for rnd in (1, 2):
                got = scores[name, rnd, split]
                check(f"Z {name} round {rnd} {split} starts", got.keys() == baseline.keys(), True)
                by_arm[row["arm"], rnd][row["block"]] = sum(got.values())
                if row["arm"] == "T" and rnd == 2:
                    changes.update(got[j] - baseline[j] for j in baseline)
        totals = [sum(by_arm[a, rnd].values()) for a in "STH" for rnd in (1, 2)]
        check("Z " + split + " arm totals", totals, target)
        print(f"Z/assignment.csv + scores.csv | {split}, 6 programs per arm x {n} shared shots")
        for i, name in enumerate(("outcomes", "trajectories", "mechanism")):
            print(f"  {name}: first {totals[2*i]}/{6*n}, second {totals[2*i+1]}/{6*n}")
        if split == "original":
            check("Z trajectory gains and losses", (changes[1], changes[-1]), (49, 50))
            continue
        check("Z weakest T1 vs strongest S2",
              (min(by_arm["T", 1].values()), max(by_arm["S", 2].values())), (156, 150))
        for a, b in ("TS", "HT"):
            left, right = by_arm[a, 2], by_arm[b, 2]
            diff = [left[k] - right[k] for k in left]
            extreme = sum(abs(sum(d*s for d, s in zip(diff, signs))) >= abs(sum(diff))
                          for signs in itertools.product((-1, 1), repeat=6))
            check(f"Z {a}-{b} extreme swaps", extreme, 2)
            # Both raw p-values are 2/64, so both Holm adjustments equal 4/64.
            print(f"  {a}-{b}: {100*mean(diff)/n:+.1f} pp, p={extreme}/64, Holm p={2*extreme/64:.4f}")


def clicks():
    records = unique(rows("V/twins.csv"), ["seed", "method"], "V twins")
    summary = unique(rows("V/twin_summary.csv"), ["method", "scope"], "V summary")
    check("V pairs", len(records), 1024)
    check("V summary groups", len(summary), 6)
    seeds = {key[0] for key in records}
    check("V distinct seeds", len(seeds), 512)
    print("V/twins.csv + twin_summary.csv | paired replays, post hoc isolated subset")
    for m, target in (("Cycle", (491, 300, 0)), ("CycleBlind", (479, 0, 0))):
        cases = [records[s, m] for s in seeds]
        for r in cases:
            label = f"V {m} seed {r['seed']}"
            check(label + " index", int(r["index"]), int(r["same_until"]) + 1)
            check(label + " isolated subset", bit(r, "isolated", label) <= bit(r, "scheduled", label), True)
            for world in ("stable", "hidden"):
                check(label + " " + world, bit(r, world+"_return", label),
                      int(r[world+"_action"] == r["up"]))
        for scope in ("all", "scheduled", "isolated"):
            selected = [r for r in cases if scope == "all" or r[scope] == "1"]
            counts = Counter((r["stable_return"], r["hidden_return"]) for r in selected)
            gain, loss, both = counts["0", "1"], counts["1", "0"], counts["1", "1"]
            ref = summary[m, scope]
            check(f"V {m} {scope}", (len(selected), loss+both, gain+both, gain, loss),
                  tuple(int(ref[k]) for k in ("n", "stable_return", "hidden_return", "gained", "lost")))
            if scope == "isolated":
                check("V " + m + " isolated", (len(selected), gain, loss), target)
                print(f"  {m}: changed next check {gain+loss}/{len(selected)}, from {len(cases)} pairs")


if __name__ == "__main__":
    questions()
    calibration("W")
    calibration("J")
    pushing()
    authors()
    clicks()

