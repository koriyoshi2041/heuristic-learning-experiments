[**English**](README.md) · [简体中文](README.zh-CN.md)

# What Heuristic Learning Leaves Behind

A robot can inherit a stroke. It can also inherit a way to learn what kind of table it is playing on. This repository contains the programs, measurements and analyses behind our study of heuristic learning.

**Try the same shot on two tables.** On both tables the robot missed both practice shots. A direct strike came within 10 cm on neither table. A tap followed by a strike came within 8.5 cm on just one. Those two answers select a different stroke for the next shot.

![Two practice shots, four possible observations, and a matched replay on two tables](figures/gallery/two-probes.png)

The green circle is the 5 cm scoring target. Across 64 new tables with 96 turns each, the robot scored **4,363 hits** when it kept the two distance tests, versus **4,113** when it kept two hit indicators. Practice uses two turns per table. The two illustrated replays are separate from those totals. [Try the decision rule](data/O/USAGE.md) or [inspect the measurements](data/O).

## Run an offline check

Use Python 3.10+ with assertions enabled. Run from the repository root. The quick check uses only the standard library and verifies the three first-tap conditions, the illustrated strokes and the five dual-arm tasks.

~~~sh
python3 -B verify.py --quick
~~~

For the checksum audit and the full set of included checks, install NumPy in your environment. The checks read recorded outcomes. They do not train models, call APIs or run physics simulations.

~~~sh
python3 -m pip install numpy
python3 -B verify.py
~~~

## Follow a result back to its evidence

| Question | Comparison | Open the experiment |
|---|---|---|
| Which part of a stroke mattered? | On 89 difficult development shots, widening the steering limit took hits from 27 to 30. Reducing the first tap to 0.88 of its original strength gave 89. | [Controller and replay](methods/tap/USAGE.md) · [Trajectories](data/TAP) · [18 coding sessions](data/Z) |
| When should a robot look again? | On 24 shared starts, a fixed command replay recovered the displaced J zero times. The feedback controller recovered it every time. | [Five dual-arm tasks](five/USAGE.md) |
| What can two histories teach the same program? | After one observation, two programs that had agreed on all 16 inputs disagreed on eight. | [One observation](history/USAGE.md) · [Two observations](second/USAGE.md) |
| Can a bad recommendation still be useful? | After a 45° rotation, the old rule scored 15.14 steps on target. Pooling four jobs scored 22.70. Grouping them by the old action scored 27.97. | [Update rule](data/PUSH/receive.py) · [Replay](data/PUSH/verify.py) |
| What did the hand sense? | Changing friction between fingers and changing friction against the pen had different effects. | [Contact controls](data/I) · [Post-contact decision](data/S) · [Timing](data/L) |
| Which evidence will a program see next? | One click changed the next check in 300 of 491 matched pairs of simulated feeds. | [Simulator](methods/recommend/USAGE.md) · [Actions](data/V) |
| When is practice worth its cost? | Compare a fixed stroke, adjustments during a shot, and calibration before work. | [Paired starts](data/T) · [Practice costs](data/O/results) · [Second shot](data/H) |
| What can a successor reuse? | A route, an ordering of search, a warning or a test that reveals a forgotten response. | [Planning and control](supplement/README.md) · [Search and control code](methods) · [More experiments](EXPERIMENTS.md) |

[Data guide](DATA.md) maps the paper's lettered evaluation panels to records, units and shared samples. [Experiment index](EXPERIMENTS.md) links the other studies by question. [Figure gallery](figures/gallery) contains selected views. The robotics measurements are simulations. The recommendation streams are synthetic. ARC programs are specific to each puzzle or game. Multiple seeds on one problem remain repeated measurements.

## Rebuild the figures

Install the Python packages in [requirements.txt](requirements.txt), Poppler's pdftoppm and Arial or Liberation Sans. Choose a new output directory.

~~~sh
python3 -m pip install -r requirements.txt
python3 -B figures/make.py --out results/figures
~~~

This renders 22 quantitative figures as PDF and PNG. Files are named by subject so the links survive changes in figure numbering. The illustrated overview is provided separately as [SVG](figures/gallery/two-probes.svg). Files ending in .gz use gzip. Read numeric traces with numpy.load(path, allow_pickle=False).

Each study describes its own scope. Some include a simulator or an executable solver. Others contain paired outcomes, scoring code or summary measurements. New actions that would change the subsequent trajectory require the corresponding environment.

## Reuse

The [MIT License](LICENSE) covers the original code, documentation, figures and experiment data here to the extent the contributors hold those rights. External benchmarks, simulators, models and other third-party materials retain their own terms. [Sources and dependencies](SOURCES.md) gives the upstream projects and where to obtain inputs. When building on a result, please cite *What Heuristic Learning Leaves Behind* and link the experiment and commit you used.
