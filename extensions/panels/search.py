"""Search and score with either fitted ordering or hand-coded alternatives."""
import time, json
from pathlib import Path
from generate import materialize, fingerprint, render
BUDGET = 32
from operators import CODES, arrays, coarse, evidence, fits, ordering, program


def solve(task, arm, weights):
    pairs, queries = arrays(task)
    assert len(pairs) == len(queries) == 2

    def prediction(j):
        return fingerprint([program(x, j).tolist() for x in queries])

    first = prediction(0)
    initial_ok = fits(pairs[:1], 0)
    # Reveal the second example after the common first answer.
    last_ok = fits(pairs[1:], 0)
    u, v = pairs[1]
    residual = fingerprint((v - program(u, 0)).tolist())
    same = (first, int(initial_ok), int(last_ok), residual)
    trace = [0]
    submission = ""
    ranked = 0.0
    if initial_ok and last_ok:
        submission = first
    else:
        tick = time.perf_counter()
        before, after = [evidence(coarse(x, y)) for x, y in pairs]
        order = ordering(arm, before, after, weights)
        ranked = time.perf_counter() - tick
        assert sorted(order) == list(CODES)
        for j in order[: BUDGET - 1]:
            trace.append(j)
            if fits(pairs, j):
                submission = prediction(j)
                break
    count = len(trace)
    assert count == BUDGET or submission
    flags = "F" * (count - 1) + ("P" if submission else "F")
    return (
        same,
        dict(
            arm=arm,
            attempts=count,
            programs=" ".join(map(str, trace)),
            checks=flags,
            submission=submission,
        ),
        ranked,
    )


if __name__ == '__main__':
    import csv
    root = Path(__file__).resolve().parent
    weights = json.loads((root/'weights.json').read_text())
    questions,labels,_ = materialize(1)
    with (root/'outcomes.csv').open() as f:
        for r in csv.DictReader(f):
            key=r['id']
            task=questions[key]
            expected=fingerprint([render(x['input'],labels[key]) for x in task['test']])
            for column in r:
                if column.endswith('_cost'):
                    _,result,_=solve(task,column[:-5],weights)
                    assert result['attempts']==int(r[column])
                    assert result['submission']==expected
    print('Verified every final prediction and attempt count.')
