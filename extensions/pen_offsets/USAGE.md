# What survives when the joint offsets are removed?

Run `python -B check.py` here with Python 3.10+ and NumPy. It recomputes the motion selection, the success of every recorded trial, and paired differences. All measurements are from a simulated dexterous hand.

For each of 80 release seeds we tested an ordinary pen and a pen with changed mass and inertia (`w`, multiplier), contact friction (`mu`, multiplier), and center of mass (`com`, signed displacement in meters). The first 0.96 seconds were common to every motion. If the pen was still in play, a selector used joint readings to pick one of 14 motions for the rest of the 60 seconds. Success required contact, a full run without touching the ground or a simulation warning, and at least 10 net effective turns in either direction. The turn count integrates the signed area swept by the horizontal projection of the pen axis, divided by 2π.

| Condition | Original | Fixed R1 | Selected | Zero offsets | Redrawn offsets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 66 | 66 | 66 | 66 | 55 |
| Changed | 19 | 36 | 40 | 31 | 25 |

R1 had the highest average calibration score. On changed pens, selection gained 5 percentage points over R1 (paired 95% interval −3.75 to 13.75). In a follow-up ablation, we kept the selected motion, timing and smoothing fixed and set its 22 joint offsets to zero. Ordinary outcomes matched drop for drop. On changed pens the original offsets rescued 15 drops and lost 6 compared with zero offsets. The net gain was 11.25 points (0 to 22.50). We resampled paired drops within each of four equally sized perturbation strata 30,000 times. The redraw control replaces the offsets with a random vector of the same length.

The selector reached its decision on 70 changed pens and used five motions. Across all 80 drops, 54 had at least one successful motion in the measured library. Of the 14 opportunities it missed, H1 succeeded on 10. The selector never picked H1 on those 70 decisions. This coverage calculation uses all measured outcomes in hindsight.

## Replay boundary

- `calibration.csv` contains 24-second scores from ten drops per motion in each of five calibration settings. The selector weights completion at four turns by 95% and normalized movement quality by 5%.
- `decisions.csv` supplies the five sensor probabilities at the common prefix. For early failures, `all=orig` is a placeholder. `eye` and `prefix` in both tables are fingerprints of the launch and common joint readings.
- `outcomes.csv` contains one row per seed, condition and motion or intervention. `steps` counts 5 ms physics steps. An empty `ground_ms` means the pen did not hit the ground. `reused=1` marks an unchanged trial because the decision was never reached or the selected offsets were already zero.
- `selector.py` implements the fitted sensor model, decision and motor transformation. `reader.json` holds the fitted coefficients. `programs.json` gives the dwell in 20 ms commands, smoothing fraction and offset vector in radians. For new inputs, pass the measured and empty-hand joint traces at the same launch phase to `predict`, then supply the resulting probabilities and `utility()` to `choose`. The `poses` function takes an external 8 × 22 base gesture table, phase, motion name, seed and intervention.
- The check starts from recorded sensor probabilities and physical measurements. The [upstream Unitree task and reference motion](https://github.com/Trinkle23897/beating-neural-nets/tree/e474aa969ba603e232554e2f2ac97b1f5824fb5d/unitree) and [simulator assets](https://github.com/unitreerobotics/unitree_dex5s_pen_spin) are external. The archive omits simulator binaries, base poses and raw joint trajectories.
