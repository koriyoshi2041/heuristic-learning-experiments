# Choosing among closely related grips

Run `python3 -B check.py` here with Python 3.10 or later and NumPy. Each of seven fixed pen conditions has 24 paired MuJoCo releases and six policies. `weight` scales the default 35 g mass and inertia. `mu` scales hand-to-pen friction. Success requires contact, 60 seconds off the ground and at least ten absolute net rotations. The table contains the scored trials with a fingerprint of each common motion prefix.

[exact.py](exact.py) counts all ordered six-trial schedules without replacement. The smaller library tries three policies twice each. The larger one tries all six once. Only binary success is visible. Ties use the fixed priority order in [check.py](check.py). The chosen policy then runs for 18 new releases. Later success is 58.75% versus 64.84%. Counting all trials gives 58.20% versus 63.56%.

A single condition accounts for most of the gain. At 37.8 g and 1.52 times normal friction, the slow policy succeeds once and variant v15 succeeds 18 times in 24 releases. Fixed v05 is the strongest individual policy in hindsight across the full panel. The code in [offsets.py](offsets.py) applies the offsets to a caller-supplied eight-by-22 gesture table, keeping the first cycle common. No third-party simulator or gesture data are required for the offline check.
