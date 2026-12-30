"""Reproduce community physics tests with our pose-based controller. No RGB required."""

import json, sys, os, hashlib, argparse
from pathlib import Path
from functools import lru_cache
import numpy as np, mujoco as mj

root = Path(__file__).resolve().parent
upstream = Path(os.environ.get("ACT_ROOT", root / "11M-ACT")).resolve()
if not (upstream / "sim/__init__.py").is_file():
    sys.exit("Point ACT_ROOT at the 11M-ACT checkout. See USAGE.md.")
sys.path.insert(0, str(upstream))
import sim

base = upstream / "test"
plan = json.loads((base / "cases.json").read_text())


@lru_cache
def prepare(t):
    with np.load(base / "initial.npz") as f:
        init, objects, goals = [
            f[t + "_" + k] for k in ("initial_state", "objects", "goal")
        ]
    return sim.load(t), init, objects, goals, np.load(base / "forces.npz")


def gen(t, m, d):
    import controller

    assert Path(controller.__file__).resolve() == root / "controller.py"
    return controller.play(t, m, d)


def case(t, group, i):
    m, init, obj, goals, forces = prepare(t)
    r = plan["cases"][t][group][i]
    d = sim.reset(m, t, init[i], obj[i])
    force = forces[f"{t}_{group}_{i}"] if r["length"] else None
    return (
        m,
        d,
        goals[i],
        r["focus"],
        {r["start"] + j: v for j, v in enumerate(force)} if force is not None else {},
    )


def test(args, policy_factory=gen):
    t, g, i = args
    if g in ("hard", "control"):
        from scenes import setup

        m, d, goal, focus, forces = setup(t, i, g)
    else:
        m, d, goal, focus, forces = case(t, g, i)
    h = plan["horizon"][t]
    policy = policy_factory(t, m, d)
    vmax = 0.0
    ok = True
    seen = []
    events = []
    previous = None
    before = []
    for k in range(h):
        action = next(policy)
        assert action.shape == (16,) and np.isfinite(action).all()
        if k in forces and k - 1 not in forces:
            previous = d.body(focus).xpos.copy()
        if k in forces and k - 1 not in forces and g == "hard":
            before.append(bool(sim.reached(t, d, goal)))
        sim.step(m, d, action, t, focus, forces.get(k))
        if k - 5 in forces and k - 4 not in forces and previous is not None:
            events.append(
                round(float(np.linalg.norm(d.body(focus).xpos - previous) * 1000), 2)
            )
        vmax = max(vmax, float(np.abs(d.qvel).max()))
        if not np.isfinite(d.qpos).all() or vmax > 50:
            ok = False
            break
        if k >= h - 10:
            seen.append(bool(sim.reached(t, d, goal)))
    final = {
        o: np.round(np.r_[d.body(o).xpos, d.body(o).xquat], 5).tolist()
        for o in sim.OBJECTS[t]
    }
    return dict(
        task=t,
        group=g,
        index=i,
        success=ok and len(seen) == 10 and all(seen),
        steps=k + 1,
        vmax=round(vmax, 4),
        final10=sum(seen),
        before=before,
        shift_mm=events,
        end=final,
    )


def replay(i):
    """Open-loop vs closed-loop responses to the same external forces."""
    actions = []

    def record(*args):
        for a in gen(*args):
            actions.append(a.copy())
            yield a

    clean = test(("jepa", "control", i), record)
    if not clean["success"] or len(actions) != 980:
        raise ValueError(f"Undisturbed recording failed for seed {i}")
    replayed = test(("jepa", "hard", i), lambda *args: iter(actions))
    aware = test(("jepa", "hard", i))
    if not replayed["before"][0] or replayed["shift_mm"][0] != aware["shift_mm"][0]:
        raise ValueError(f"First disturbance mismatch for seed {i}")
    return dict(
        index=i,
        clean=clean["success"],
        replay=replayed["success"],
        feedback=aware["success"],
        displacements_mm=aware["shift_mm"],
        replay_end=replayed["end"]["J"],
        feedback_end=aware["end"]["J"],
        sha=hashlib.sha256(np.asarray(actions).tobytes()).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=["episodes", "replay", "external"])
    parser.add_argument(
        "--count", type=int, help="Starts per condition. Defaults to all."
    )
    args = parser.parse_args()
    maximum = {"episodes": 300, "replay": 24, "external": 80}[args.suite]
    n = maximum if args.count is None else args.count
    if not 1 <= n <= maximum:
        parser.error(f"Count must be in [1,{maximum}]")

    def emit(row):
        print(json.dumps(row, separators=(",", ":"), allow_nan=False), flush=True)

    if args.suite == "external":
        for task in ("jepa", "cube", "pen", "airpods"):
            for group in ("clean", "mild", "strong"):
                for i in range(n):
                    emit(test((task, group, i)))
    else:
        for i in range(63497021, 63497021 + n):
            if args.suite == "replay":
                emit(replay(i))
            else:
                for task, group in [
                    ("jepa", "hard"),
                    ("airpods", "control"),
                    ("pen", "control"),
                    ("jepa", "control"),
                    ("cube", "control"),
                ]:
                    emit(test((task, group, i)))


if __name__ == "__main__":
    main()
