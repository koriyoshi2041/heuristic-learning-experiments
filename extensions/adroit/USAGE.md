# A hand that keeps a grasp

Run `python3 -B check.py` here with Python 3.10 or later. The check uses only the standard library. The three tables record paired episodes of Gymnasium Robotics AdroitHandDoor-v2, AdroitHandHammer-v2 and AdroitHandRelocate-v2. Each lasts 200 steps. The first success step is one-based, with −1 for a miss. `last` is the final flag, and `over25` records more than 25 successful steps in total. The last two columns give task-specific components of the initial and final observations.

On Relocate, closing directly on the ball succeeded at the last step once in 64 trials. A grasp displaced 18 mm from the center reached the target in all 64 trials and held it in 46. Reducing finger closure after the lift kept the ball at the target in all 64. The other comparisons ask when to withdraw from a swinging door and how to angle a hammer using the visible nail height.

For optional simulation, install Gymnasium 1.4.0, Gymnasium Robotics 1.4.3, MuJoCo 4.2.0 and NumPy in an isolated environment. Choose fresh output names.

```sh
python3 -B evaluate.py Door direct,hook,feedback 10000 48 new_door
python3 -B evaluate.py Hammer fixed,feedback 10000 64 new_hammer
python3 -B evaluate.py Relocate center,feedback,steady 20000 64 new_relocate
```
