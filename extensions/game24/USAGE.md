# Reaching 24 with four cards

Run `python3 -B check.py` to verify the saved outcomes for all 1,362 puzzles, including the common 100-puzzle subset at zero-based indices 900–999. Forward searches keep five or ten first moves. Inverse search with integer intermediates solves 1,346. Exact rational arithmetic solves every task. The work columns report counters specific to each algorithm.

For fresh solutions, place the upstream [24.csv](https://github.com/princeton-nlp/tree-of-thought-llm/blob/master/data/24/24.csv) in this folder. Run `python3 solve.py`, `python3 verify.py` and `python3 integer_dp.py` in order. These standard-library programs generate expressions, independently verify each submitted expression and enumerate integer feasibility for all four-card hands. The 16 hands requiring fractions fall outside the common subset.
