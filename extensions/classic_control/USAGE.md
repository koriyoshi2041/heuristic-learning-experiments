# Timing, braking and balance

Run `python3 -B check.py` with Python 3.10 or later. The check uses only the standard library and verifies 128 paired starts per policy and condition. The simulation policies use current Gymnasium observations. Each named function in [policies.py](policies.py), [wind_policies.py](wind_policies.py) and [balance.py](balance.py) maps a single observation to an action.

- MountainCar-v0 measures reaching the goal within 200 steps. Compare rightward thrust to velocity-dependent switching.
- Pendulum-v1 requires the last 40 steps to stay within 0.1 radians of upright with absolute angular speed at most 0.25 radians/s.
- LunarLander-v3 requires positive terminal reward, both legs in contact and total score at least 200. The separate wind panel uses a fresh seed range and tests each policy with and without wind. The v5 rule passes all 128 calm starts and 38 of 128 windy starts.
- CartPole-v1 measures balance through 500 steps. Acrobot-v1 measures completion within 500 steps. In `balance.csv`, lag counts queued actions with the queue initially filled by the first command. Power scales the force or torque. At four steps of CartPole delay the brake and slight rules succeed 71 and 128 times. At three steps of Acrobot delay the swing and anticipate rules succeed 45 and 128 times.
