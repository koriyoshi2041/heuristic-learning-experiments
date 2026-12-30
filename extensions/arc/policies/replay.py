"""Optional offline evaluation of one game using locally installed environments."""
import csv
import importlib
import sys
from pathlib import Path
import numpy as np
from arc_agi import Arcade, OperationMode
from arcengine import GameAction

def main(key):
    with (Path(__file__).resolve().parents[1] / "arc3.csv").open() as f:
        panel = [r for r in csv.DictReader(f) if r['game'][:4] == key and r['seed'] == '0']
    if not panel:
        raise SystemExit("Choose a four-character game ID from arc3.csv.")
    env = Arcade(operation_mode=OperationMode.OFFLINE).make(panel[0]['game'], seed=0, save_recording=False)
    route = importlib.import_module(key).route
    def frame():
        return np.array(env.observation_space.frame[-1], dtype=np.uint8)
    for row in panel:
        plan = route(frame())
        it = iter(plan)
        action = next(it, None)
        for step in range(1, int(row["actions"])+1):
            if action is None:
                raise RuntimeError("Plan ended before level completion")
            if isinstance(action, (tuple, list)):
                state = env.step(GameAction.ACTION6, data=dict(x=int(action[0]),y=int(action[1])))
            else:
                state = env.step(GameAction[f"ACTION{int(action)}"])
            if state.levels_completed >= int(row['level']):
                break
            if state.state.name != "NOT_FINISHED":
                raise RuntimeError(state.state.name)
            action = it.send(frame()) if hasattr(it,'send') else next(it,None)
        assert state.levels_completed == int(row['level']) and step == int(row['actions'])
        print(key, row['level'], step)
    assert state.state.name == 'WIN'

if __name__ == '__main__':
    main(sys.argv[1].lower())
