# BabyAI

Keep the sibling `minigrid/` directory alongside this one. The language agent reuses its local map and navigation code. Use Python 3.12 in a fresh virtual environment and run here.

```sh
python -m pip install -r requirements.txt
python -B language.py 3 1033976940 --task BossLevel-v0
for task in BossLevel-v0 GoToSeq-v0 UnlockToUnlock-v0 BlockedUnlockPickup-v0 KeyCorridorS6R3-v0 PutNextLocal-v0; do
  python -B language.py 123 100 --fresh 635081 --task "$task" --log scores.jsonl
done
```

The first run tests a single mission. The loop appends results to `scores.jsonl`, so choose a fresh path for each evaluation. The string `123` requests three policies on the same 100 seeds per task. Version 1 follows instructions and unlocks doors. Version 2 also removes obstacles and checks the destination before pickup. Version 3 checks access after placing an item. Match records by task, seed and version.
