# When to spend reserved capacity

If the number of future items is known, an online packing rule can relax its acceptable gap near the end of the stream. A short forecast makes this rule use up space too early. This study supplies more information than the separate feasible-bin comparison.

Run `python3 -B check.py` to compare all policies on each stream. In horizon.csv, 24 streams per family use seed 432187 + j. WB has 5,000 items per stream and capacity 100. OR has 500 items and capacity 150. Numeric modes give the forecast as a percentage of the actual length. The policy switches to best fit after the forecast expires. Static holds the gap tolerance fixed, ClockStop removes the end effect, NoDup removes the duplicate-gap penalty, and Fun reports the external [FunSearch](https://github.com/google-deepmind/funsearch) comparator.

On WB an accurate forecast used 2,008.71 bins on average, versus 2,017.08 with static tolerance. A 20% underestimate used 2,025.96. In reserve.csv a separate 16 streams per family use seed 72814 + j, with 3,000 items for WB and 700 for OR. Guard adjusts tolerance using the number of open bins with at least 20 units left, whereas Pool uses that signal alone. Relative to Old on WB, Guard lowers average usage from 1,215 to 1,212.31 under a 20% underestimate, and raises it from 1,204 to 1,206.69 with an accurate forecast.

The generators use NumPy default_rng. WB multiplies Weibull draws of shape 3 by 45, rounds and clips to 1–100. OR draws uniform integers 20–100 inclusive. The `forecast_rule` generator in rules.py returns each selected bin index for the original or guarded policy. The archive contains per-stream scores. Timing is in CPU milliseconds and holes count positive residual capacities at most 12.
