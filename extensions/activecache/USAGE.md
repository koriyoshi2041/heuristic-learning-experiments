# Which queued job should run next?

Each simulated cache has eight queued jobs. A job presents one of 16 input types and a batch of 128 requests. The cache chooses between admitting all misses and a guarded admission policy. After the first two jobs, the active rule chooses the input where its possible explanations disagree most. It observes only the cost of the action taken. The comparison uses the same learner in arrival order.

Run `python3 -B check.py` to score the masks on eight types outside the entire queue and add the cost of observation. Each of two runs pairs 768 streams across eight environments. The two directions of the old cue receive weight 3/12 each. The remaining six get 1/12 each. Every environment contributes a held-out estimate from 512 batches per input. Keep the stream together across environments and methods.

After six jobs, active ordering saved 0.662 and 0.603 misses per unseen batch. Completing six jobs cost more. Adding 16 expected batches drawn uniformly across all inputs still saved 5.85 and 5.52 misses in total. After all eight jobs the advantage was near zero. The calculation charges cache misses and excludes scheduling delays.

The choices tables encode input order as hexadecimal digits. Mask bit j selects guarded admission on input j. Methods choose, only3 and static select repeatedly through job six, only at job three, or once for the remaining queue. A always runs unconditional admission. The tables of summary estimates give 95% percentile intervals from 4,000 stream resamples. Optional `python3 simulate.py` requires NumPy and produces separate replay directories. The 512 paired historical jobs calibrate the interpretation of single outcomes.
