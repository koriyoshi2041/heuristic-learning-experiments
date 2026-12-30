# Joint reinsertion for single-machine scheduling

An urgent job may be cheaper to deliver late if several other jobs then meet their deadlines. The objective sums each job's lateness beyond its due time multiplied by its penalty weight. The search takes out one to four jobs and uses dynamic programming to interleave them with the remaining jobs while keeping each subsequence in order.

Run `python3 -B check.py` to compare penalties on all 125 [OR-Library wt100](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html) instances at seeds 31, 41 and 59. The random insertion and swap baseline (1) totals 82,012,210. Joint reinsertion (11) totals 81,896,048, with 237 wins, 89 ties and 49 losses. The table includes a dispatching baseline (0), nearby insertions (2) and mixed insertion and swap search (15). Use the reference column as a benchmark value.

All searches allow 2,048 full penalty-evaluation equivalents including 16 common initial scores. The dispatching baseline stops after those scores. Each dynamic-programming transition is charged, with a full check of the result. Build `c++ -O3 -std=c++17 tardy.cpp -o tardy`. Supply job count (at most 100), budget, method and seed followed by processing times, weights and due dates on standard input.
