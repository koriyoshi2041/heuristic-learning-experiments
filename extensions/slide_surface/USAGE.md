# Four shots on a new surface

Run `python3 -B check.py` with Python 3.10 or later and NumPy. The check recomputes choices and scores from stored FetchSlide-v4 simulations. The controller chooses one of four candidate shots for the surface. Inputs to the selector are calibration outcomes. Friction coefficient and cone type index the evaluation conditions.

In the compass panel, each condition uses eight pairs of calibration starts. For a four-shot decision each stroke uses the same first start. The eight-shot version uses both. Across four friction values and two contact models, choosing the stroke by final distance succeeds on 84.41% of jobs after four trials and 92.71% after eight. Four dedicated straight and diagonal probes give 94.27%.

The separate fresh panel uses four distinct starts per decision, 24 decisions and 48 held-out work starts per condition. The observed motion of the four ordinary shots suffices to match the dedicated probes at 90.10%. The history-based rules fit the earlier calibration data. Test rates average over calibration panels and held-out starts, which are shared across methods. Trials do not count toward these work rates.

[selection.py](selection.py) compares final success, error, reward and estimates of friction inferred from coasting. [replication.py](replication.py) also compares choices from historical measurements. Missing friction estimates are marked `nan`. The `post_hoc` row uses the best fixed candidate per condition in hindsight. No simulator or external assets are needed for the checks.
