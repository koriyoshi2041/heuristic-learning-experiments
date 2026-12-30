"""Common paths for the two cache studies."""

import argparse
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "data"


def arguments(description, *, data=None, outputs=()):
    parser = argparse.ArgumentParser(description=description)
    if data:
        parser.add_argument(
            "--data",
            type=Path,
            default=REFERENCE / data,
            help=f"Input directory (default: data/{data})",
        )
    if outputs:
        parser.add_argument(
            "--out",
            type=Path,
            required=True,
            help="Output directory outside data/; existing files are protected",
        )
    args = parser.parse_args()
    if not __debug__:
        parser.error(
            "Checks require Python assertions. Run without -O or PYTHONOPTIMIZE."
        )
    if data:
        args.data = args.data.resolve()
        if not args.data.is_dir():
            parser.error(f"Missing input directory: {args.data}")
    if outputs:
        out = args.out.resolve()
        if out.is_relative_to(REFERENCE.resolve()):
            parser.error(
                "The data/ tree is read-only. Choose another output directory."
            )
        for name in outputs:
            if (out / name).exists() or (out / name).is_symlink():
                parser.error(f"Output exists: {out / name}. Choose a fresh directory.")
        out.mkdir(parents=True, exist_ok=True)
        args.out = out
    return args
