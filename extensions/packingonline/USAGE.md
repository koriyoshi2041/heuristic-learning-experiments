# Choosing among feasible bins

The priority function sees the arriving item and an array of feasible residual capacities. It favors bins whose current residual capacity is common and penalizes creating another common gap. Each of 12 synthetic streams has 5,000 items and capacity 100. The generated items are Weibull draws of shape 3, multiplied by 45, rounded and clipped to 1–100.

Run `python3 -B check.py` to count occupied bins from the assignment sequences. The [FunSearch](https://github.com/google-deepmind/funsearch) comparison used 24,301 bins overall and the frequency rule used 24,273. The latter saved bins in nine streams and tied in three. These assignments are compared within the same stream, independently of offline bin packing.

Run `python3 priority.py` with NumPy to regenerate the inputs and check every bin's capacity for both strategies. Bin indices begin at one for Fun and zero for the frequency rule. The stream seed is 615113 plus the zero-based j column. The recorded mode 25.0.50.20 names the parameters of the new priority function. The external baseline implementation is available from its source.
