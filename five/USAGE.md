# Five tasks for a pair of simulated arms

A robot arranges four letters. What happens if an external force pushes the J away twice? On the first 24 starts, replaying the commands of a successful undisturbed run restored the letters **0/24** times. Reading the poses again restored them **24/24** times.

[Jiayi Weng’s challenge](https://x.com/Trinkle23897/status/2137792253796175998) follows [RoboParty’s INTACT-Zero demonstrations](https://roboparty.github.io/INTACT-Zero/). We used two simulated PiPER arms in [rippuzzle’s 11M-ACT environment](https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8). The controller receives the task name, robot model, current control targets and object and gripper poses directly. It emits 16 targets at 20 Hz.

[controller.py](controller.py) contains the entire 5,035-byte policy including inverse kinematics, with LF line endings. The byte count excludes Python, dependencies, evaluation code and simulator assets. [readable.py](readable.py) gives a more readable implementation. Look at the `letters` loop to see where it checks the block before closing the gripper.

## Check the measurements

Run from this directory using Python 3.10+ and its standard library.

```sh
python3 -B verify.py
```

[episodes.jsonl](episodes.jsonl) gives one record per task and seed, from 63497021 through 63497320. [scenes.py](scenes.py) defines the sampling ranges. Both letter conditions use the same starts. Each task passed on 300/300 starts.

| Task | Goal |
|---|---|
| jepa · control | Arrange J, E, P and A within 20 mm and 20° of their targets. |
| jepa · hard | Restore the arrangement after two timed pushes of the J. |
| cube | Turn one face by −90° within 0.11 rad and set the cube upright on the table. |
| pen | Stand both markers in the cup. |
| airpods | Place the earbud in the left slot and close the lid. |

Each run must complete its horizon with finite poses, peak absolute generalized velocity at most 50 and the goal satisfied for all ten final frames. The last three tasks also require the grippers to withdraw. For the two pushes, the letters must be in place before each force pulse and each pulse must displace the J by at least 20 mm. Pulses last 100 ms and range from 0.29 to 0.38 N. The median displacement over 600 pushes was 58.08 mm.

Each row includes the task, condition, index, recorded success, step count, peak velocity, number of successful final frames and final poses (metres followed by a scalar-first quaternion). The verifier also checks the two pre-push flags and measured displacements in millimetres. The earbud records come from evaluating the final lid check. The other records use identical task branches, checked by comparing the Python syntax trees outside the earbud branch.

[replay.jsonl](replay.jsonl) pairs the first 24 letter starts with the same two pulses under both controllers. It includes the SHA-256 digest of the clean action array, the final J poses and the live controller’s displacements. These starts overlap the main evaluation.

[external.jsonl](external.jsonl) reports a separate stress test on the upstream suite. Each task reuses the same 80 starts across conditions. Perturbations can target different objects, such as the earbud under mild forces and the lid under strong forces.

| Task | Clean | Mild | Strong |
|---|---:|---:|---:|
| Letters | 80 | 73 | 60 |
| Cube | 80 | 34 | 10 |
| Markers | 80 | 52 | 24 |
| Earbud | 80 | 65 | 80 |

## Run the simulator

Use Python 3.12 and Git. Fetch only the upstream simulation and test inputs into a separate checkout. The commands below run one start per condition and print JSON records.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export ACT_ROOT="$(mktemp -d)/11M-ACT"
git clone --no-checkout --filter=blob:none https://github.com/rippuzzle/11M-ACT.git "$ACT_ROOT"
git -C "$ACT_ROOT" sparse-checkout init --cone
git -C "$ACT_ROOT" sparse-checkout set sim test
git -C "$ACT_ROOT" checkout --detach 8533bf30343477ed0408229fa8af19685395bbd8
.venv/bin/python -B simulate.py episodes --count 1
.venv/bin/python -B simulate.py replay --count 1
.venv/bin/python -B simulate.py external --count 1
```

Omit `--count 1` for the full panel. Use a new output file for each run. The evaluator uses upstream physics, models and per-frame goal tests. The offline verifier uses saved measurements.
