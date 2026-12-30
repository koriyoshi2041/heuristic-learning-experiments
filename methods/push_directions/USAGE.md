# Which way should a correction act?

Run `python -B check.py` in this directory with Python 3.11 and NumPy. It validates all matched starts, counts gains and losses, and resamples 28 simulated FetchPush stations 10,000 times. The intervals keep all seven starts, conditions and methods within each station together.

For each start we ran ordinary control, rotated commands, coupled axes and a change in rotation during the push. The arm sees hand, block and goal positions. It estimates the previous command's effect from hand displacement. Each feedback term reads one projection of the error and updates the next horizontal correction in a paired direction. The memory resets for every push.

The baseline and the 128-term controller had identical final outcomes on ordinary pushes (195/196). Under the three disturbances the count rose from 547 to 578 of 588, with 36 gains and 5 losses. The block spent 3.63 more steps in the target on average (95% interval 2.83 to 4.48). The mean improved at 27 of 28 stations.

Shuffling which direction each term writes to gave 493/588. Eight terms already gave 576. Two simple controls, updating four matrix entries directly or estimating rotation alone, each reached 580. The linear terms combine exactly into a 4 × 4 map. In the CSV, `rankN` denotes N terms, regardless of the resulting matrix rank. Each station draws its own set of directions and shares the initial segment across widths.

## Optional simulator replay

This directory uses the shared [FetchPush controller and setup](../push/USAGE.md). Keep both directories side by side. With a fresh Python 3.11 environment run

```sh
python -m pip install -r ../push/requirements.txt
python -B replay.py --stations 1 --out sample.csv
python -B replay.py --stations 28 --out full.csv
```

Output files are created exclusively. Match rows to `measurements.csv` by station, start, condition and method. The signature fingerprints the initial observation and goal. Each push lasts 50 steps of 40 ms. The `steps` column counts steps within the 5 cm target radius and `end` indicates success at the final step. Contact dynamics can vary across numerical environments.
