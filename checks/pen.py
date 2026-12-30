"""Follow each release through the two continuations and the contact-based choice."""
import csv
from pathlib import Path
from collections import Counter

def records(name):
    with (Path(__file__).resolve().parents[1]/"data"/name).open() as f:
        return list(csv.DictReader(f))

friction = records("I/mechanism.csv")
for hand, pen, expected in [("2","1",(14,15)),("1","2",(0,0))]:
    trials = [r for r in friction if (r["hand_x"],r["pen_x"],r["policy"]) == (hand,pen,"original")]
    assert len({r["seed"] for r in trials}) == len(trials) == 16
    switched = sum(r["selected"]=="repair" for r in trials)
    turning = sum(int(r["still_turning"]) for r in trials)
    assert (switched,turning) == expected
    print("Finger and pen friction multipliers",hand,pen,"switches",switched,"original spins",turning)
starts = records("S/heldout.csv")
choices = records("S/heldout_choices.csv")
runs = {(r["seed"],r["mu"],r["role"]):int(r["full"]) for r in starts}
assert len(runs)==len(starts)==512
assert len({(r["seed"],r["mu"]) for r in choices})==len(choices)==256
for mu,expected in [("1",(109,97,108)),("2",(0,26,23))]:
    cases = [r for r in choices if r["mu"]==mu]
    assert len(cases)==128
    assert all(int(r["full"]) == runs[r["seed"],mu,r["choice"]] for r in cases)
    scores = [sum(runs[r["seed"],mu,m] for r in cases) for m in ("normal","grip")]
    scores.append(sum(int(r["full"]) for r in cases))
    assert tuple(scores)==expected
    print("Friction",mu,"normal, grip, selected",scores)
delay = records("L/test.csv")
assert len(delay)==len({(r["seed"],r["delay"],r["policy"]) for r in delay})==288
for case,expected in [("original",11),("online",22)]:
    batch = [r for r in delay if r["delay"]=="6" and r["policy"]==case]
    assert len(batch)==24 and sum(int(r["success"]) for r in batch)==expected
    print("Delay 120 ms",case,expected,"/ 24")
