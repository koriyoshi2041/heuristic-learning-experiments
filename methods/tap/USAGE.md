# How much room does a lighter tap leave for the second stroke?

A simulated Fetch arm nudges a puck, measures the new line to the goal and strikes. On 89 long, oblique development shots, a lighter tap left a median **5.27 cm** more travel for the final correction. Each intervention starts from the same 89 positions across ten tables. These starts informed the choice of the intervention.

| Method | First tap multiplier | Absolute limits on x, y corrections | Hits |
|---|---:|---|---:|
| `prior` | 1.00 | 0.05, 0.08 | 27/89 |
| `free` | 1.00 | 0.10, 0.22 | 30/89 |
| `tap0.88` | 0.88 | 0.05, 0.08 | 89/89 |

The multiplier applies to both horizontal tap commands before lag compensation. The limits apply to the learned adjustment of the final strike. A hit requires a final 3D distance **strictly below 5 cm** after 50 steps.

## Check or replay

Run from this directory. The first command uses only the Python standard library and [shots.csv](../../data/TAP/shots.csv).

```sh
python3 -B verify.py
```

For simulation use Python 3.11 with the pinned Gymnasium Robotics and MuJoCo packages. The default replay runs all three conditions on the illustrated start, rD01 / 181500414. Add `--all` to check all 267 runs.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -B replay.py
.venv/bin/python -B replay.py --all
```

The replay checks the start fingerprint, success, re-aiming step, planar distance remaining and terminal error. It also checks all 153 positions in [paths.csv](../../data/TAP/paths.csv) within 1e-7 cm. The original measurements used Python 3.11.14 on ARM64. Floating-point differences across platforms can affect physics rollouts.

## What the controller sees

[controller.py](controller.py) uses the environment observation and an estimate from two fixed calibration shots. The policy here implements the long, oblique branch used by this panel. The replay uses only table and seed to choose starts from the measured panel. Scores and trajectories enter the checks after the rollout.

- [tables.csv](tables.csv) gives the ten table settings. The simulator uses friction `mu` and previous-command weight `w`. The controller estimates them from signed endpoint errors in metres, along and across the shot, for a direct stroke (`uS,vS`) and a two-part stroke (`uT,vT`).
- [library.csv](library.csv) pairs the same four observations with 444 reference settings. The estimator averages the nearest four settings with inverse squared distance weights.
- [training.csv](training.csv) contains 1,600 shots on 20 separate tables. Each row contains an identifier, estimated settings, motion features at re-aiming, x and y command offsets and signed terminal errors. A regularized regression fits the response of endpoint error to the offsets. All three interventions share the fit.

The plotted example belongs to an earlier 200-shot panel as well. Four other controllers missed it there. In this three-way replay, the lighter tap succeeds. Its extra 4.17 cm of travel is the difference for that one start.
