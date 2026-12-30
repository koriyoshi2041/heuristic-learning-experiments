# Completing a candidate clique

Each graph has a planted 23-vertex clique. The mixture parameter q controls how often an outside vertex samples its degree into the clique independently instead of using a tightly concentrated count. Each graph seed shares the same planted vertices and outside edges across q. Keep these families together for uncertainty estimates.

Run `python3 -B check.py` to regenerate each graph from its seed, compare its hash, check every claimed edge and count exact recoveries. Modes 4, 3, 5 and 6 use local search, spectral search, a fixed combination and a search selected by inspecting the graph. Modes 10 and 11 retain a shortlist drawn from a low-rank projection. Mode 11 also admits common neighbors from the full graph.

In `test.csv`, 16 seeds × six intermediate mixtures give 96 graphs of size 620. Mode 4 found the exact planted members 26 times, mode 10 did so 52 times, and mode 11 did so 78 times. The table retains q = 0 and 1 as separate endpoints. In `scale.csv` (700 vertices, 12 seeds, six mixtures), modes 4 and 11 recovered 32 and 49 of 72. The size column measures the legal clique, which can differ from the planted set.

The solver reads the output of `graphs.pack(graph)` from standard input. On macOS build with `c++ -O3 -std=c++17 search.cpp -o search -framework Accelerate`. Arguments are mode, solver seed and CPU milliseconds, e.g. `./search 11 8761 180`. Use 9241 for the larger graphs. Solutions in the CSV use zero-based indices. Timing and the number of search steps depend on the platform.
