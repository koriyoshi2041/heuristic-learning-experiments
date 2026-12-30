# Can finger motion tell a hand when to smooth its commands?

Run `python -B check.py` with Python 3.11 and NumPy. It checks the independent confirmation panel for a simulated pen-spinning hand. We used the same 64 release seeds for pens of 17.5, 35 and 70 grams. Every drop ran both schedules, which shared the first 0.96 seconds. Success required touching the pen, keeping it off the ground for 60 seconds and completing at least ten net effective turns in either direction without simulation warnings.

Both schedules slow the reference motion from 120 to 140 ms per gesture. One also averages consecutive target commands. The selector measures the median absolute difference between observed joint angles and a phase-matched empty-hand trajectory. It smooths when the difference is below 0.00250 radians. The observation uses samples 10 through 47 of a 48-frame cycle at 50 Hz, all 22 joints and Gaussian sensor noise with a standard deviation of 0.0015 radians.

| Schedule | 17.5 g | 35 g | 70 g | Total |
| --- | ---: | ---: | ---: | ---: |
| Slow | 46 | 60 | 57 | 163/192 |
| Slow with smoothing | 55 | 59 | 47 | 161/192 |
| Select from finger motion | 53 | 59 | 56 | 168/192 |

Compared with fixed slow motion, the gain was 2.60 percentage points (95% interval −0.52 to 5.73). Randomly allocating the same number of smoothing choices across the three masses within each release seed would give 161.33 expected successes. Selection gained 3.47 points (1.74 to 5.56) over that control. We resampled release seeds 20,000 times, keeping masses and schedules paired.

`measurements.csv` provides the precomputed median in radians, launch and prefix fingerprints, first contact and ground times in seconds, 5 ms physics step count, warning flag, signed net turns and outcome. A blank ground time means the pen stayed above the ground. The check begins at the median. For new readings `smooth.py` computes the median and transforms an externally supplied 48-frame reference cycle. The [reference controller and scene](https://github.com/Trinkle23897/beating-neural-nets/tree/e474aa969ba603e232554e2f2ac97b1f5824fb5d/unitree) are external.
