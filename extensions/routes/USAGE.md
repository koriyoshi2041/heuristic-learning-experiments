# Preserving promising route segments

Run `python3 -B check.py` to recompute the gap to the published optimum and check the per-instance candidate budget. Each instance uses three paired seeds (509, 1301, 2707). Scores count runs. Pair comparisons within each instance and seed. The original coordinates and benchmark instances are external.

* [CVRPLIB](http://vrp.atd-lab.inf.puc-rio.br/index.php/en/) B and P sets. A randomized savings construction followed by local search (−1) reached 60 optima in 141 runs. Repairing selected parts of the route (3) reached 96. Each run uses 6,000 × customers² candidate checks.
* [TSPLIB95](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/) Euclidean instances with 107–442 cities and no mandatory edges. Multistart local search (−1), double bridge with 2-opt (1) and an additional relocation and acceptance rule (3) reached 16, 42 and 43 optima in 81 runs. Each uses 240 × cities² candidate checks.

Compile either kernel with C++17, e.g. `c++ -O3 -std=c++17 tsp.cpp -o tsp`. Both read standard input and take mode, seed and budget multiplier as arguments. For `tsp`, supply the city count then coordinate pairs. For `cvrp`, supply customer count, vehicle count and capacity, then depot and customer triples (x, y, demand). Use the original benchmark dimensions. Times are recorded separately from candidate counts.
