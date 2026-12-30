# MiniGrid

Use Python 3.12 in a fresh virtual environment. Run here.

```sh
python -m pip install -r requirements.txt
python -B run.py 4 0 152263235
python -B evaluate.py
```

The first run uses one seed on ObstructedMaze-Full-v1. The last command writes `maze_test.jsonl` for versions 2 and 4 on ObstructedMaze, BlockedUnlockPickup and KeyCorridor. Each task uses the same 100 seeds sampled with 180534. Compare rows by environment, seed and version. The agent sees the default local view, direction and mission. Version 4 revisits keys when it discovers a matching lock and checks continued access when setting items down.
