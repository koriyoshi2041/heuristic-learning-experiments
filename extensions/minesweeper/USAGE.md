# Expert Minesweeper

Run `python3 -B check.py` to audit all six policies on the same 1,000 seeds. Each board has 30 × 16 cells and 99 mines. The random opening and its neighbors are safe. Use the engine's win flag to score each game. The opened-cell counter may include a mine. The two engine baselines omit opening coordinates.

Modes −1 and −2 are ordinary and bounded least squares from the [external engine](https://github.com/Hegemege/minesweeper-solver-python). Modes 0 and 1 use local deductions and subset differences. Mode 2 combines component counts subject to the remaining mine total, winning 525 games versus 459 for bounded least squares. Mode 3 adds a preference for potential information gain. The policies share boards and differ in computation.

For an optional simulation, supply the engine's `board.py` with its dependencies separately. Build the policy with `c++ -O3 -std=c++17 -fPIC -shared solver.cpp -o solver.so`, then run `python3 run.py 2 913610 1000`. The C++ policy reads only visible cells, flags and unknowns.
