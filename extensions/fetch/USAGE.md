# Fetch arm control

Run `python3 -B check.py` here with Python 3.10 or later. The check uses only the standard library. Records come from 50-step Gymnasium Robotics FetchPush-v4, FetchPickAndPlace-v4 and FetchSlide-v4 trials. Compare commands by seed within each task. A hit requires a distance below 0.05 m on the measured step. `final` uses step 50 and `ever` allows any step. First-hit medians include only episodes with hits.

[arm.py](arm.py) defines the NumPy policy. Construct a fresh `Controller(task, version)` on reset and call it on the observation dictionary. For pushing, compare direct motion (0), axis-aligned movement (1) and alignment with braking (3). For pick and place, compare vertical lift (0) to lifting while moving toward the target (1). For sliding, compare a distance-dependent strike (1) with a rule that can tap and re-aim (8).

The matched single-strike comparison in `single.csv` reuses 52 starting states from the 512-shot panel. It records 23 final hits with one strike and 43 with the paired controller. Count these starts once when summarizing the panel.
