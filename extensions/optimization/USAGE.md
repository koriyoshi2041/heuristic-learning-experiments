# Graph and scheduling experiments

Run `python3 -B check.py` for a standard-library audit of matched seeds, budgets and reference comparisons. Each table contains one row per instance, seed and policy mode. A reference hit is an objective equal to the listed benchmark value. Mean gaps give each run equal weight. For maximization, subtract the ratio of achieved to reference value from one. For minimization, subtract one from that ratio. Multiply by 100 for percentages.

| Table | Pairing and comparison | Search budget per run |
|---|---|---|
| clique | 34 DIMACS graphs × three relabelings. Local and greedy search (4) reached 84 reference values. Spectral candidate screening (3) reached 101. | 180 ms |
| color | 44 DIMACS graphs × three seeds. TabuCol (1) reached 62 references and the hybrid (6) reached 71. The 12 square queen graphs account for 18 and 30 hits. | 150 ms |
| shop | 82 job shops × three seeds. Tabu search (2) and structured priority and restart rules (6) had mean gaps of 5.828% and 4.010% to the reported upper bounds. | 16,384 schedule evaluations |
| cover | 22 weighted set covers × three seeds. Repair (2) reached 31 references. Filtering candidates by cost for each uncovered requirement (5) reached 44. | 60 ms |
| facility | 32 p-median instances × three seeds. Best swap (1) reached 64 optima, immediate improving swaps (2) reached 74. The 12 uncapacitated facility cases have p = 0 and form a separate panel. | 45 ms |
| cut | 15 Gset graphs × five seeds. Adding component-wise recombination (4) to a relaxed tabu search (3) reduced the mean gap from 1.319% to 1.219%. | 70 ms |

The DIMACS graph and job-shop comparisons use new seeds on benchmark families already explored. Cover, facility and cut use held-out instances. CPU limits are targets. The tables record actual times. Inspect the C++17 search kernels for the additional control modes. Verifying solution feasibility requires the original benchmark data.

## Solver interfaces

Use data from the respective DIMACS benchmarks, [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/info.html) and Gset. Compile kernels separately with `c++ -O3 -std=c++17`. Each reads standard input. Arguments are mode, seed and CPU milliseconds except for `shop.cpp`, which takes mode, number of evaluations and seed.

* `search.cpp` uses LAPACK (link with `-framework Accelerate` on macOS). Supply vertex and edge counts on one line, then lower-triangle binary rows as in DIMACS binary graphs without the metadata header.
* `color.cpp` reads vertex and edge counts followed by zero-based edge pairs. `cut.cpp` accepts one-based weighted edges with weights ±1.
* `shop.cpp` expects job and machine counts followed by zero-based machine and duration pairs for each job. `cover.cpp` takes row and column counts, column prices, then a count and one-based column indices for each row.
* `locate.cpp` reads a native binary array of three 32-bit dimensions (sites, clients, p), then 64-bit integer opening fees and a row-major distance matrix. Use all-pairs shortest paths with zero fees for p-median. Scale facility costs by 100,000 for the uncapacitated panel.
