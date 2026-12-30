# Recognizing a contact change while spinning

Run `python3 -B check.py` here with Python 3.10 or later and NumPy. The MuJoCo hand starts with one observation of a falling pen. During rotation a detector reads joint angles with added noise. Friction increases, decreases or stays fixed during each of 32 paired releases. The 64 changed trials share those releases. Success requires contact, a full 60 seconds off the ground and at least ten absolute net rotations.

`base` and `fixed` always use their respective motions. `tempo` and `react` share one detector. The first slows down at the alarm. The second also adds joint offsets. They achieved 27 and 30 successes on the changed trials, compared with 18 for the base motion. The interval for the incremental effect of the offsets includes zero. All four motions succeeded 24 times on the 32 unchanged releases. The check uses 30,000 paired bootstrap draws over releases.

`step` and `steps` count 5 ms simulation steps. `fire` counts 20 ms samples, with zero for no alarm. `eye` and `hash` are fingerprints of the initial input and the resulting trajectory. `mu` is the friction multiplier. The environmental change time and multiplier are scoring fields.

[detector.py](detector.py) computes the alarm on the most recent 96 samples of 22 noisy joint angles, comparing joint differences one cycle apart with phase-specific weights. The decision averages 12 samples. [offsets.py](offsets.py) splices a slower motion at the current phase. It takes the original eight-by-22 gesture table as an external argument. The recorded scores support paired checks without the third-party hand environment or its gesture table.
