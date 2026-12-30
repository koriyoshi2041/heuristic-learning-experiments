# Allocating a character budget

The detector considers 20 languages. Every ten characters the stopping rule checks whether the leading language has at least two more pattern matches than the runner-up. It stops at that margin, at the end of the text, or after 80 characters. The adaptive rule spends a greater share of its reading budget on ambiguous prefixes.

The matched fixed-length control mixes two neighboring prefix lengths. The script control stops after ten characters when a non-Latin rule fires and mixes two longer lengths otherwise. The mixture probabilities match the mean number of visible characters without using correctness. The tables report the expected performance of these randomized policies. Reading cost counts characters, excluding computation for repeated matching.

On the external panel of 7,000 messages from [Papluca](https://huggingface.co/datasets/papluca/language-identification/blob/aa56583bf2bc52b0565770607d6fc3faebecf9e2/test.csv), the margin rule got 6,133 correct (87.61%) at 26.04 characters on average. The matched fixed-length and script controls reached 78.61% and 83.20%. The panel keeps the 14 shared labels, 500 messages each. The original [micro-langid sample](https://github.com/krisgale34/micro-langid/blob/306b9e4463ada92012d0cd8b4dd2c09d96bce7ad/data/heldout_2368.json) contains 2,368 messages. Latin rows form subsets with separately matched budgets.

Run `python3 -B check.py` to verify the archived aggregate counts, proportions and mixture calculations. `stop.py` supplies the stopping rule and expects an external scoring function such as the [compact detector](https://x.com/heydengai/status/2137525329367589094). Text, per-message predictions and third-party classifier parameters are outside this archive.
