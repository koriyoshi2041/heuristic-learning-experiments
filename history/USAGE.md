# Two histories for the same cache learner

Run from the repository root with Python 3.10 or later. The read-only check uses the standard library. It reconstructs the actions after one paired trial and scores them on 240 held-out batches per site in [data/B](../data/B). Each batch has 128 requests.

在仓库根目录使用Python 3.10或更新版本。只读核查仅用标准库，从已存记录推回一次成对试验后的选择，再按每站240批留出数据计算缺页数，每批128次请求。

```sh
python3 -B history/verify.py
```

The two histories preserve every input's records but assign them to different sites. Both policies switch eight decisions from A to B. Four switches coincide. The output reports mean misses with each history and a uniform prior. A positive II minus I favors I. The check also averages 2,000 blocks per exchange size in `predict_blocks.csv` and compares them with `predict.csv`.

两份历史保留每种输入的全部记录，改变记录所属的站点。两版各有八个选择从A改成B，其中四个相同。输出列出两份历史和均匀先验的平均缺页数。乙减甲为正表示甲更好。脚本还对每种交换规模的2,000个块取均值，与预测表核对。

## Optional commands · 可选命令

The following commands need NumPy. The first recomputes means and paired bootstrap intervals from saved scores. The second group generates new files from the original seeds. Give each group a fresh output path outside `data/`. Existing files are protected.

以下命令需要NumPy。第一条用已有分数复算均值与配对自助法区间。第二组按原种子重新生成数据。两组分别使用数据目录以外的新路径，脚本会保护已有文件。

```sh
python3 -B history/stats.py --out results/summary
```

```sh
python3 -B history/run.py --out results/B
python3 -B history/stats.py --data results/B --out results/B
python3 -B history/predict.py --out results/B
python3 -B history/verify.py --data results/B
```

[workload.py](workload.py) implements the cache. [learn.py](learn.py) fits partitions and predicts actions. The two main runs use seeds 433612 and 904522 with 128 blocks each. The exchange study uses seed 610249037.

[workload.py](workload.py)实现缓存，[learn.py](learn.py)从旧记录拟合分组并预测动作。两轮主实验的种子为433612与904522，每轮128块。交换实验使用种子610249037。
