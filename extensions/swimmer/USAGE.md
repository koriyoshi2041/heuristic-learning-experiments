# Steering a two-joint swimmer

Run `python3 -B check.py` here with Python 3.10 or later. The check uses only the standard library. The recorded Swimmer-v5 evaluations use 40 seeds in each of two disjoint panels. Average return across the 80 paired starts was 356.04 for the feedback policy and 315.98 for the [Minari SAC checkpoint](https://huggingface.co/farama-minari/Swimmer-v5-SAC-expert) evaluated locally. Mean maximum lateral displacement fell from 5.08 to 0.83 metres. Training budgets differ.

In `holdout.csv`, `wave` uses a separately tuned waveform. In `replication.csv`, `blind` removes the orientation coefficient from the feedback rule and `pulse` removes all six observation coefficients. The four columns after policy and return report the step count, net x and y movement in metres, and maximum absolute y displacement relative to the start.

The NumPy controller in [policy.py](policy.py) accepts `action(obs, t)`. Reset the clock to zero each episode. It combines three angles and three angular velocities with a shared sine and cosine clock. The recorded evaluation used Gymnasium 1.4.0 and MuJoCo 4.2.0. Checkpoint SHA-256 was `027d0ee781c13a008446119ea316c0597515abdcbab1aeb726199fe1f1003ecb`.
