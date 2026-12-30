[**English**](README.md) · [简体中文](README.zh-CN.md)　 /　 [Experiments](EXPERIMENTS.md) · [Data](DATA.md) · [Figures](figures/gallery)

# What Heuristic Learning Leaves Behind

![A pelican spins a pen with a mechanical hand.](figures/pelican.png)

A simulated hand seemed to know how slippery a pen was just 180 milliseconds after we dropped it. When we watched the replay, **the pen was still in the air.**

The fingers had brushed against each other. We had changed the friction of the whole hand. When we changed only the friction against the pen, the hand kept using its usual grip and the pen stopped spinning every time.

We tried closing the hand on thin air. By subtracting that motion from the way the fingers moved around the pen, we could pick out what the hand had felt on contact. A program that used this signal to choose a grip kept the pen spinning for a full minute on 23 of 128 high-friction trials, up from zero.

In **heuristic learning**, a person or a coding agent tries out ideas, studies the mistakes and writes what they learn into a program. **What does the program inherit from all that work?** Sometimes it's a good move. Sometimes it's a way to notice a mistake, a test for deciding which past experience applies, or a rule for learning from the very next attempt.

We study these possibilities by taking working programs apart. We can give two copies of a program different pasts, erase one observation, or change what a robot can sense while leaving its movements alone.

[Explore the pen experiment](checks/pen.py) · [See the contact measurements](data/I/mechanism.csv) · [Inspect the grip choices](data/S)

## What can a robot learn from two misses?

A robot slides a puck toward a target. On each new table it gets two practice shots, one direct strike and one light tap followed by a strike. It can remember one bit about each shot.

The obvious question is *Did it go in?* On 58 of 64 tables, both shots missed. As far as the robot could tell, all 58 tables were the same.

We used 40 earlier tables to find questions whose answers helped the robot choose a stroke **later**. Did the direct shot finish within 10 cm of the target? Did the two-part shot finish within 8.5 cm? A shot still had to finish less than 5 cm away to score.

![Two tables where both practice shots missed. The second shot came close on only one table, so the robot chose different strokes for the same next shot.](figures/gallery/two-probes.png)

Try the decision yourself. From the repository root, run these two commands with Python 3.10 or later. They use only the standard library.

```sh
python3 -B data/O/deploy.py 00 0.248 0.683
python3 -B data/O/deploy.py 01 0.248 0.683
```

The last two numbers describe the direction and distance of the same upcoming shot. Change just the second answer from **no** to **yes** and the program switches from a direct strike (`S`) to a tap and strike (`T`).

Across 64 new tables, the robot scored **4,363 hits instead of 4,113** in the same 6,144 turns, including practice. The two shots in the illustration come from a separate replay. [Run the comparison](data/O/USAGE.md) or [inspect the practice shots](data/O/trials.csv).

## Explore the experiments

| Question | What we changed |
|---|---|
| [What helps a coding agent find the right edit?](data/Z) | We showed agents the same twelve shots. Some saw only the starts and scores. Others could follow the puck and read the motor commands. [Compare the results.](figures/gallery/authors.png) |
| [Why would a lighter tap help?](methods/tap/USAGE.md) | We gave the arm more room to correct the final strike by changing the first one. [Compare the paths.](figures/gallery/tappaths.png) |
| [What counts as the same experience?](history/USAGE.md) | We kept every cache score and changed which requests came from the same site. After one identical trial, the two programs disagreed on eight of sixteen decisions. [Give them a second trial.](second/USAGE.md) |
| [Can a bad recommendation still be useful?](data/PUSH) | We rotated a block-pushing task until the old advice became unreliable. Its successor used the old answers to group jobs and learned a new move for each group. [Read the update rule.](data/PUSH/receive.py) |
| [When should a robot look again?](five/USAGE.md) | We disturbed a letter as two arms arranged the word JEPA, then compared replaying the original commands with looking again and correcting the placement. |
| [What will the program get to see next?](methods/recommend/USAGE.md) | We changed one click in a simulated feed and followed the recommendations until the program tried an alternative again. [Inspect the paired streams.](data/V) |
| [When does practice pay for itself?](data/O/results) | We counted practice against the robot's turn budget and varied how long it stayed at each table. [Compare learning during a shot.](data/T) |
| [What can another solver inherit?](supplement/README.md) | We tried different ways to spot a route about to disappear in [mazes](methods/minigrid), [box puzzles](methods/boxoban) and [traffic](methods/mapf). In [ARC](extensions/arc/USAGE.md), we wrote a test that could catch a wrong path even when the final grid was right. |

The [experiment index](EXPERIMENTS.md) also covers flight, locomotion, perception, scheduling, search and optimization. The [data guide](DATA.md) maps each comparison in the paper to its records and identifies which comparisons share the same trials. Robot experiments use simulation. ARC programs were developed one puzzle or game at a time.

## Work with the results

**Recompute results from recorded trials.** The quick check uses standard Python. It covers the first tap, the two tables above and five dual-arm tasks. The full check also verifies file hashes and requires NumPy.

```sh
python3 -B verify.py --quick
python3 -m pip install numpy
python3 -B verify.py
```

**Run a new experiment.** To change the way the cache learns, start with [the learner](history/learn.py) and [generate new histories](history/USAGE.md). To change a robot's actions, use the relevant simulator. Individual study guides distinguish executable experiments from analyses of saved trials. [Sources and dependencies](SOURCES.md) lists the external inputs.

**Rebuild the figures.** Install Poppler's `pdftoppm` and either Arial or Liberation Sans. Choose a fresh output directory. The script writes 22 plots in PDF and PNG. The [two-table illustration](figures/gallery/two-probes.svg) is available as an editable SVG.

```sh
python3 -m pip install -r requirements.txt
python3 -B figures/make.py --out results/figures
```

## Citation and license

If you build on an experiment, please cite *What Heuristic Learning Leaves Behind* and link to the experiment and commit you used.

The [MIT License](LICENSE) covers the contributors' original code, data, documentation and figures. [Third-party resources](SOURCES.md) retain their own terms.
