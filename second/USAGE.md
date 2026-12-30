# What the second observation reveals

Run from the repository root with Python 3.10 or later. Both commands use the standard library. The read-only check uses [data/TWO](../data/TWO), comparing the old records for each input and each pair of inputs, checking the 43 observation histories, and recomputing target losses from the saved scores.

在仓库根目录使用Python 3.10或更新版本。两条命令都只用标准库。只读核查比较每个输入及每对输入的历史记录，检查43种观察序列，再用已存分数复算目标输入上的损失。

```sh
python3 -B second/verify.py
```

With two distinct inputs observed, all 24 ordered outcome sequences give different decisions on the third input across the two archives. Savings are measured against a learner that keeps pairwise counts. A positive number means fewer misses on the third input. The four trial executions are counted separately in `paid4` and added to the target loss in `total5`.

在两个不同输入上各观察一次后，24种有序结果都让两份历史在第三个输入上产生不同选择。比较基准保留所有两两频数，正值表示第三个输入的缺页数更少。四次试验执行的成本单列在`paid4`中，加上目标损失得到`total5`。

## Optional generation · 可选生成

[receiver.py](receiver.py) implements the learner. [run.py](run.py) uses the [shared cache simulator](../history/workload.py) with seeds 301168913 and 429116725. Each run has 128 blocks of 48 sites. Choose a fresh output directory outside `data/`.

[receiver.py](receiver.py)实现学习器。[run.py](run.py)使用同一套缓存模拟器和种子301168913、429116725。每轮128块，每块48站。请指定数据目录以外的新输出路径。

```sh
python3 -B second/run.py --out results/TWO
python3 -B second/verify.py --data results/TWO
```
