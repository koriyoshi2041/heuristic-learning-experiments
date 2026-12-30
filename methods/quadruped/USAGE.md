# Quadruped recovery

Use Python 3.12 in a fresh virtual environment. Run here with DeepMind Control Suite and MuJoCo.

```sh
python -m pip install -r requirements.txt
python -B restart.py --count 1 --out example.csv
python -B restart.py --out scores.csv
```

The first command after installation evaluates a single seed. The full run uses 40 seeds from `seeds.json` and frozen gait and rolling parameters from `gait.json`. All policies receive the same motor override from 10.0 to 10.8 seconds. The harness enables the variants at onset. `continue` maintains the gait, `recover` uses posture feedback, and `ease` starts the gait at reduced amplitude after recovery.

Compare rows by seed and policy. `remaining_return` sums rewards after release. `regain_s` gives the first qualifying one-second window or −1. End posture and speed average the final two seconds. Simulator results can vary by platform.
