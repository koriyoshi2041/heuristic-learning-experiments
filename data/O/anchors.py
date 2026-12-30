"""Check the two illustrated replays against a separate batch of 128 anchors."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from deploy import instrument, pack_book, receiver

def read(name):
    with Path(__file__).with_name(name).open() as f:
        return list(csv.DictReader(f))

trials = {r["table"]: r for r in read("trials.csv")}
anchors = read("anchor.csv")
assert len(anchors) == len({(r["table"],r["grid"]) for r in anchors}) == 128
with TemporaryDirectory() as tmp:
    path = Path(tmp) / "routing.bin"
    pack_book(path)
    for r in anchors:
        probe = trials[r["table"]]
        bits = [instrument(m, float(probe[m+"_m"])) for m in "ST"]
        assert r["message"] == "".join(map(str,bits))
        act = receiver(*bits, path=path)(float(r["a"]), float(r["L"]))
        assert act == r["pair"]
    for r in read("endpoints.csv"):
        if r["phase"] == "practice":
            with (Path(__file__).parent/"raw"/(r["table"]+"_probes.csv")).open() as f:
                ref = dict(next(csv.DictReader(f)), table=r["table"])
        else:
            ref, = [s for s in anchors if (s["table"],s["grid"]) == (r["table"],r["grid"])]
            assert r[r["pair"]] == "1" and r["S"] != r["T"]
            print(r["table"],r["message"],r["pair"],"error (cm)",round(float(r["d"+r["pair"]])*100,1))
        assert all(ref[k] == v for k,v in r.items() if v and k != "phase")
