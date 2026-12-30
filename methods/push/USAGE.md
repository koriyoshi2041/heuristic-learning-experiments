# FetchPush under actuator changes

Use Python 3.11 in a separate virtual environment. Run here with Gymnasium Robotics and MuJoCo.

```sh
python -m pip install -r requirements.txt
python -B evaluate.py --stations 1 --out example.csv
python -B evaluate.py --out results.csv
```

The small run evaluates one station. The full panel uses 32 stations, three starts each, six conditions and 18 policies. Each 50-step trial starts with fresh controller state. `settings.json` and `motion_fit.csv` hold fixed parameters. The controller receives hand, block and goal positions.

Masks 1, 2, 4 and 8 enable corrections for delay, rotation, gain and drift. `matrix` and `free` use the same matrix update. The former caps the horizontal correction at 0.32. The latter sets the cap above the attainable range. Both clip each action component to the environment limits.

Match rows by station, start, condition and method. Equal `command_group` values within a start and condition indicate identical recorded command fingerprints. Group numbers depend on method order. `steps` counts steps within the target radius and `end` indicates final success. Small numerical changes in contact simulation can affect the scores.
