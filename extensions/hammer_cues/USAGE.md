# Picking a diagnostic hammer trial

Run `python3 -B check.py` with Python 3.10 or later and NumPy. The simulation uses AdroitHandHammer-v2 dynamics and an artificial sensor conflict. Two resets supply nail heights a and b. Sensor coordinate 44 shows a before step 60 and b thereafter. The true height is either the first or the second value, with the choice fixed across episodes and both cases weighted equally. The hammer acts on the selected height at step 60. Success is the simulator flag at step 200.

Each of 128 menus contains eight candidate pairs. The random policy uses the first pair. The disagreement policy chooses the pair producing the greatest change in swing command. Both execute one episode using the early reading. On success the policy keeps reading early, and on failure it switches to the late reading. As a result, the disagreement trial succeeds less often immediately (131 versus 177 out of 256) but identifies the reliable reading more often (253 versus 207). Generating the menu uses 16 resets versus two for the random policy.

The estimated downstream success rates, 99.29% and 88.41%, combine selection frequencies with scores from an independent panel of 256 test pairs per condition. They exclude the trial itself. The check resamples menus and test pairs separately. The additional persistence and repeated-attempt calculations are exploratory.

For optional simulation, install [requirements.txt](requirements.txt) and run `python3 -B evaluate.py new_results` in a fresh environment. This writes new measurements to an unused directory.
