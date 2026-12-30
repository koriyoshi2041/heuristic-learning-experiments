# Fifteen puzzle

IDA* uses a fixed limit of four million node expansions per board. Mode 1 adds linear conflicts to Manhattan distance. Mode 2 takes the stronger of a disjoint five-tile pattern partition and its transpose. Mode 4 maximizes over three such partitions and their transposes. Pattern table construction is separate from the search budget.

Run `python3 -B check.py` for the standard-library audit. On the 100 new boards generated with seed 286954, modes 1, 2 and 4 solve 60, 88 and 98. The checker reconstructs the boards and replays every recorded solution. UDLR moves the blank. The target is 0 through 15 with 0 at upper left. Blank step counts denote budget exhaustion. For the Korf set, 52, 87 and 100 solutions match the reference lengths. Those rows contain only scores and search statistics.

For optional fresh runs, use `c++ -O3 -std=c++17 solve.cpp -o solve` and `python3 bench.py 286954 4 4000000` in this directory. The Korf run substitutes `korf` for the seed and requires [test_full.txt](https://github.com/Lee-Li-404/15Puzzle_Search/blob/main/test_full.txt) from the benchmark source.
