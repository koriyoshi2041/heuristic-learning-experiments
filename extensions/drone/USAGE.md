# Updating waypoints for a frozen drone pilot

In a simulated race, the map gives the approximate position of each gate. Inside 70 cm the drone sees the gate’s actual center. We kept the PPO pilot’s weights, base route and clock fixed. Updating the ten target points supplied to the pilot raised finishes from **3/32 to 26/32**. All three original finishes were retained.

We used [TUM’s LSY Drone Racing simulator, Level 2](https://github.com/learnsyslab/lsy_drone_racing/tree/b68b703351f7c964197a1bf8e2d871dc7079674e). A lap requires five directional crossings in order 1, 2, 3, 4, 2. The simulator runs at 500 Hz and receives an attitude command at 50 Hz. The course layout, vehicle properties and start are randomized within the Level 2 settings. Each comparison holds the seed fixed across controllers.

## Recompute the results

From this directory, run the following with Python 3.10+ and the standard library.

```sh
python3 -B check.py
```

[flights.csv](flights.csv) contains one row per flight. The pose and layout identifiers are the first 16 hexadecimal digits of SHA-256 digests of the initial vehicle state (position, velocity and quaternion) and the gate and obstacle geometry. [crossings.csv](crossings.csv) records the drone center immediately before and after each counted crossing, in metres in the local gate frame. The check interpolates to the plane x = 0, checks direction and the 20 cm half-width along each other axis, and counts finishes and paired gains and losses. Mean finish time uses the final crossing step divided by 50, averaged over completed laps.

| Panel | Seed range | Sensor range | Comparison | Finishes |
|---|---|---:|---|---|
| standard | 701000–701031 | 70 cm | PPO, fixed → updated | 3 → 26 of 32 |
| standard | same | 70 cm | Handwritten, fixed → updated | 1 → 31 of 32 |
| short | 702000–702015 | 42 cm | PPO, fixed → updated | 2 → 9 of 16 |
| short | same | 42 cm | Handwritten, fixed → updated | 1 → 12 of 16 |
| exit_standard | 705000–705031 | 70 cm | PPO, updated → extended exit | 22 → 28 of 32 |
| exit_short | 706000–706031 | 42 cm | PPO, updated → extended exit | 15 → 19 of 32 |
| paired20 | 41000–41019 | 70 cm | PPO, fixed → updated | 2 → 16 of 20 |
| paired20 | same | 70 cm | Handwritten, fixed → updated | 3 → 19 of 20 |
| race100 | 250000–250019 | 70 cm | Racing controller, fixed → updated | 3 → 20 of 20 |
| race100 | 250000–250099 | 70 cm | Racing controller, updated | 99 of 100 |

The 32 standard starts are separate from the 20 starts in the smaller comparison. The extended-exit panels use their own draws. The 42 cm setting is a local stress test. The first 20 starts in `race100` are part of the full 100. The 32 standard `racer_live` flights were also used to fit a short-horizon dynamics predictor for the separate fault-diagnosis study (panel U). That study evaluates the predictor on other starts.

## Controllers

- [pilots.py](pilots.py) runs the frozen upstream PPO mean actor in NumPy. Both `ppo_fixed` and `ppo_live` use the same cubic spline. The latter smoothly shifts the local waypoints after the gate becomes visible. Ten samples span the present through 0.9 seconds ahead. In `ppo_exit`, extra clearance after gate 3 extends horizontal travel by up to 9 cm before the climb.
- [manual.py](manual.py) tracks the same base spline with an attitude controller. The four fixed/live methods share speed factor 1 on the standard and short panels. In `paired20`, the manual controller uses 1.32 and the PPO controller uses 1.
- [racer.py](racer.py) uses its own line and speed factor 1.28, with corrections for poles and turns. It finished 32/32 on the standard panel. The upstream route with PPO (`ppo_original`) finished 4/32 there. The upstream attitude example (`pid_original`) finished 2/32. These are references with different routes and clocks.

## Optional simulation

[simulate.py](simulate.py) runs a single seed and method from the flight table. Use a Python 3.12 environment and a separate editable checkout of the pinned upstream project. The controller loads the checkpoint from that checkout. The recorded runs used NumPy 2.6.0, SciPy 1.18.1, Gymnasium 1.4.0, Crazyflow 0.4.0 and JAX 0.12.2. Numerical differences between installations can affect collisions.

```sh
python3.12 -m venv .venv
LSY="$(mktemp -d)/lsy_drone_racing"
git clone https://github.com/learnsyslab/lsy_drone_racing.git "$LSY"
git -C "$LSY" checkout --detach b68b703351f7c964197a1bf8e2d871dc7079674e
.venv/bin/python -m pip install -e "${LSY}[rl]" scipy==1.18.1 numpy==2.6.0 gymnasium==1.4.0 crazyflow==0.4.0 jax==0.12.2
.venv/bin/python -B simulate.py 701000 ppo_fixed
.venv/bin/python -B simulate.py 701000 ppo_live
```
