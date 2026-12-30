[**English**](README.md) · [简体中文](README.zh-CN.md)

# Additional experiments in heuristic learning

These tables contain paired outcomes from seven experiments. [check.py](check.py) verifies [CSV checksums](SHA256SUMS), matching, budgets and reported comparisons using only these tables. Run it here with Python 3 and NumPy (tested with 2.4.2).

```sh
python3 -B check.py
```

Each row records an evaluation or a set of evaluations on the same instance. The tables support numerical checks. Replaying trajectories, checking plans against maps or rebuilding controllers would require the original environments and programs. The source identifiers below refer to the original study records.

## [Block pushing](push.csv)

FetchPush-v4, panel 191792, from the controller tests and additional matrix comparison (`test.csv`, `uncapped.csv`). Each of 32 stations has three starts and six conditions. Each run lasts 50 control steps. The arm resets its estimates between runs. The primary outcome `steps` counts steps within 5 cm of the target. `end` records success on the last step.

- Methods `m00` through `m15` encode the 16 subsets of four hand-written corrections. Mask bits 1, 2, 4 and 8 compensate for delay, rotation, gain and drift. `matrix` is a matrix controller and `free` is its additional test with the extra horizontal correction cap removed.
- `normal` denotes ordinary execution. `delayturn` combines delay and rotation. `gainbias` combines reduced gain and drift. `together` combines all four. `skew` also mixes the axes and delays by two steps. `reverse` switches the sign of rotation partway through the run.
- Within a seed and condition, equal `command_group` values denote identical recorded fingerprints of the 50 issued commands. The 93-start subset was selected after evaluation by requiring agreement across all 16 masks under normal execution. It is part of the 96-start panel.

| Controller | Mean steps on target, all five perturbations | Final successes |
|---|---:|---:|
| m00 | 6.92 | 126/480 |
| free | 18.43 | 368/480 |
| m15 | 21.61 | 401/480 |

With all four corrections, the mean gain over the uncapped matrix controller was 3.18 steps [2.26, 4.15]. On the matched subset, final successes went from 123 to 387 in 465 attempts for m00 versus m15. The 95% percentile intervals resample 32 stations in pairs 20,000 times, retaining all starts and the five fixed perturbations within station. NumPy seeds are 191795 for mask comparisons and 187800 for the uncapped matrix result. The subset recomputes pooled rates for every draw.

## [Boxoban Hard](boxoban.csv)

Original evaluation files `hard0` through `hard3`, `hardlocked` and `hardfull`. IDs combine the zero-based Hard file and level. Each version records expansions and a binary solution flag. Weighted A* used a limit of 300 expansions per level for v0–v3. The limit covers search expansions. Precomputation and the cost of each expansion vary.

| Estimate or added check | Solved out of 3,332 |
|---|---:|
| v0, Manhattan matching | 789 |
| v1, reverse push distances | 2,161 |
| v2, add 2×2 deadlock checks | 2,304 |
| v3, track which side of a box the player can reach | 2,713 |

The last change gained 430 levels and lost 21. A separate comparison allowed 120,000 expansions per level with the v3 estimate. Locking boxes on targets solved 805 levels. Allowing them to move again solved 3,332.

## [Multi-agent path finding](mapf.csv)

Moving AI, initial ordering follow-up (`fresh.csv`). Eight new maps contributed six random and six even scenarios each. The job ID combines map, scenario type and file ID. `n` is the vehicle count. Each method had at most four attempts and 240,000 total node expansions per job. On retry, the first failed vehicle moved to the front.

| Initial order | First success count | Solved by the end | Total attempts |
|---|---:|---:|---:|
| s_repair, shortest first | 76 | 88 | 129 |
| volume, prioritize the same number by longest route | 73 | 82 | 113 |
| risk, prioritize vehicles that would lose access if other goals were occupied | 89 | 90 | 100 |

The risk rule plans longest first within the priority group and shortest first among the rest. These 96 jobs are a separate test of initial ordering from the later warning study.

## [Quadruped recovery](quadruped.csv)

DeepMind Control Suite, Quadruped Run, restart batch (`jam/scores.csv`). For 40 new seeds, the test imposed the same motor override for 0.8 seconds at second 10 of a 20-second episode. The disturbance was selected during development for its tendency to overturn the body. At onset, the test harness enabled the controller variants. The eased restart begins at 65% amplitude and ramps up.

| Policy | Upright and moving at end | Sustained motion after release | Mean return after release |
|---|---:|---:|---:|
| continue, ordinary gait | 1 | 2 | 26.48 |
| recover, posture-based recovery | 38 | 37 | 305.79 |
| ease, recovery with a gentle restart | 40 | 40 | 347.34 |

`end_up` and `end_speed` must average above 0.8 and 0.5 m/s respectively over the last two seconds. A positive `regain_s` identifies the first post-release one-second window with uprightness above 0.8 and speed above 1 m/s in at least 46 of 50 steps. The value −1 marks no qualifying window.

## [Falkenauer packing](packing.csv)

OR-Library, held-out set (`test.csv`). Each of eight files supplied indices 04–19 for evaluation. Both methods began with the same best-fit-decreasing packing (`BFD`). Each search targeted 85 ms of single-core CPU time and stopped when it attained the volume lower bound (`volume`). Timing was checked after each attempt. Columns ending in `_ms` report elapsed CPU milliseconds.

| Instances | Multi-start matching (pairs) at bound | Revised search (repair) at bound |
|---|---:|---:|
| U, reopen and repack selected bins | 21/64 | 54/64 |
| T, match exact triples, starting with items with few compatible triples | 24/64 | 64/64 |

## [MiniGrid](minigrid.csv) and [BabyAI](babyai.csv)

The original records are `maze_test.jsonl` and the fresh batch `language_fresh.jsonl`. Each row gives the task ID, seed, controller version, actions taken, success and reward rounded to five decimal places. Success requires positive reward. Each environment uses its own step limit. The evaluator also ends the run if the agent has no action or encounters the same planning state for a third time. Input uses the default 7×7 local view, orientation and mission. Versions are numbered separately for each suite.

The test used the same 100 seeds per task and version within a suite. Python's `random.Random(seed).sample(range(10000, 2**30), 100)` used 180534 for MiniGrid and 635081 for BabyAI. MiniGrid v2 already checked connectivity before putting an object down. V4 also reconsidered keys once a matching lock became accessible and checked access to deposited items.

| MiniGrid | Action limit | v2 | v4 |
|---|---:|---:|---:|
| BlockedUnlockPickup-v0 | 576 | 58 | 100 |
| ObstructedMaze-Full-v1 | 3,600 | 84 | 100 |
| KeyCorridorS6R3-v0 | 1,080 | 100 | 100 |

BabyAI v1 followed instructions and unlocked doors. V2 added obstacle removal and checked the destination before pickup. V3 also checked placement for access. The task generator determines the episode budget.

| BabyAI | v1 | v2 | v3 |
|---|---:|---:|---:|
| BossLevel-v0 | 82 | 99 | 100 |
| GoToSeq-v0 | 100 | 100 | 100 |
| UnlockToUnlock-v0 | 92 | 98 | 100 |
| BlockedUnlockPickup-v0 | 0 | 99 | 100 |
| KeyCorridorS6R3-v0 | 100 | 100 | 100 |
| PutNextLocal-v0 | 100 | 100 | 100 |
