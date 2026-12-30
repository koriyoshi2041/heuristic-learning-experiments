"""Offline result checks. No downloads, training, model calls or simulator runs."""
from pathlib import Path
import subprocess
import sys
from hashlib import sha256
import argparse

ROOT = Path(__file__).resolve().parent
core = """methods/tap/verify.py five/verify.py history/verify.py second/verify.py
checks/paired.py data/K/check.py data/PUSH/verify.py checks/pen.py data/T/check.py
data/O/anchors.py data/O/verify.py data/J/compact/verify.py data/M/compact/verify.py
data/X/verify.py supplement/check.py methods/push_directions/check.py methods/push_basis/check.py""".split()
if __name__ == "__main__":
    opt = argparse.ArgumentParser(description=__doc__)
    opt.add_argument("--quick", action="store_true", help="Run three small standard-library checks")
    args = opt.parse_args()
    if not __debug__:
        sys.exit("Please run Python with assertions enabled.")
    scripts = ["methods/tap/verify.py","data/O/anchors.py","five/verify.py"] if args.quick else core + [
        str(p.relative_to(ROOT)) for p in sorted((ROOT/"extensions").glob("*/check.py"))]
    if not args.quick:
        for line in (ROOT/"SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ", 1)
            path = ROOT / name
            if sha256(path.read_bytes()).hexdigest() != digest:
                sys.exit("Checksum mismatch in " + name)
    for entry in scripts:
        print("\n>>>",entry,flush=True)
        script = ROOT / entry
        subprocess.run([sys.executable, "-B", str(script)], cwd=script.parent, check=True)
    print("\nChecks passed.")
