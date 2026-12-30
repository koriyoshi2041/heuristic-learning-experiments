# Allowing a temporary retreat

The target vehicle in a six-by-six sliding-block puzzle may have to move away from its exit. Compare full A* with an A* search that forbids target retreats and restarts unrestricted if necessary. An intermediate test relaxes the blocking constraints and skips the restricted run if even that relaxation fails.

Run `python3 -B check.py` to verify solution lengths against the recorded references and reconstruct the three expansion totals. Full search uses 1,763,416 expansions over 560 difficult puzzles. Retrying takes 2,187,888. Adding the preliminary test cuts that to 2,067,153. On 1,200 ordinary puzzles full search is also cheapest. Counts combine measured search runs and exclude the cost of the preliminary test. The signal column records a sufficient condition for mandatory retreat. The mono column is zero when the restricted search failed.

IDs refer to lines of the [original puzzle database](https://www.michaelfogleman.com/rush/). The difficult panel uses wall-free puzzles with reference distance at least 34 after removing 60 development cases. Each move slides one vehicle an arbitrary feasible distance. For a fresh run compile `c++ -O3 -std=c++17 solve.cpp -o solve` and feed lines containing an ID and a board string to `./solve paths.txt` on standard input.
