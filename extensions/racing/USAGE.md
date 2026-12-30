# Speed selection from visible road

In Gymnasium CarRacing-v3 both controllers see the same kind of 96 × 96 RGB frame. Controller 0 aims for a fixed speed. Controller 4 estimates how far the road continues and increases throttle on a clear straight. The dashboard reading was calibrated against simulator speed. Lap completion comes from the environment, with a 1,000-step limit.

Run `python3 -B check.py` to audit the 24 paired tracks (17 versus 24 laps completed) and 76 additional tracks driven only by controller 4. The latter completed 99 of the combined 100 tracks. For a separate run with NumPy and Gymnasium's Box2D extra installed, use `python3 run.py 4 957407521`.
