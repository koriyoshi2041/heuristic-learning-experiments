# What does an old grouping contribute after eight shots?

Run `python -B check.py` here with Python 3.11 and NumPy. It replays action selection from paired FetchSlide-v4 simulations. Each learner starts by preferring a light tap followed by re-aiming (T) over a single stroke (S). Both actions are tried on the same four starting positions, resetting between attempts. Every learner sees the same eight outcomes. Each stroke starts with one prior success and one prior failure. T wins ties.

One learner pools the outcomes. A second uses an old boundary on the absolute lateral component of the aim direction (0.38). It learns separate stroke preferences on either side of that boundary. Two controls instead group by left versus right or by shot length. The programs get the region and feedback from the chosen stroke. The evaluation uses stored outcomes for both strokes.

After eight trials, we tested the frozen decisions on 168 new starts from the 12 regions that had received no trials. Mean success rose from 42.72% with pooled outcomes to 45.21% with the old angle boundary, a gain of 2.49 percentage points (paired 95% interval 1.26 to 3.81). The left/right and distance splits gave 41.25% and 42.46%. In a separate evaluation, the learner kept updating for 24 more shots. Counting all 32 shots, the angle split gained 0.66 successes on average (0.37 to 0.97).

## Measurements

- `starts.csv` records the absolute lateral component `a`, its sign, and aiming distance `L` in meters. The sample covers long shots with `L > 0.665` and `a < 0.448`. Breaks at 0.20, 0.38 and 0.416, a distance cut at 0.73 m and the sign define 16 regions.
- `orders.csv` gives each batch's four trial starts and 24 subsequent work starts. The frozen test pool contains 14 further starts in each region. `measurements.csv` gives final distances in meters for both strokes, with success below 0.05 m at step 50.
- The nine equally weighted tables are fixed. U uses friction 0.100. F1–F4 use 0.0885, 0.0956, 0.104 and 0.1115. D1–D3 use 0.0885, 0.104 and 0.100 with previous-command weights 0.18, 0.18 and 0.32. E uses 0.0956 with the elliptic contact cone.
- Intervals use 5,000 paired resamples of 20 batches and, for the frozen test, starts within each region. Resampling indices are shared across tables and learners. This comparison holds the trial schedule fixed. It measures transfer of the grouping rule.
