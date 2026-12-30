# Data guide · 数据指南

Letters A through Z follow the paper's table of evaluation panels. C is stored with B. Other names identify additional studies, fixed comparisons or examples. Each row points to its directory.

A至Z沿用论文样本索引中的编号。C与B共用目录。其他名称对应单独构造、固定对照或案例。各行均链接至数据目录。

| Group · 编号 | Records and unit · 记录与分析单位 |
|---|---|
| [TAP](data/TAP) | Three fixed controllers on the same 89 development shots. The paths show one shot. 三种控制条件共用89个开发起点，轨迹展示其中一球。 |
| [Z](data/Z) | 18 independent submissions in six blocks. Two rounds and two baselines share 312 starts. 18份提交分六个区组，两轮评分和两个基线共用312个起点。 |
| [AUTHOR](data/AUTHOR) | Six cache policies on the same 96 first trials, with related test streams. 六个缓存策略共用96次首试，另附相关测试流。 |
| [A](data/A) | Lookup and vote decisions on 64 streams. Subfolders hold related controls. 64条流上的查表和投票，相关对照分目录存放。 |
| [B](data/B) | Two runs of 128 blocks. Input-level records, action masks, held-out costs and key selection share blocks. 两轮各128块，保留输入记录、决策掩码、留出成本与选键数据。 |
| [C](data/B/predict_blocks.csv) | Five exchange sizes per block, 2,000 blocks. Predictions and observations are separate columns in [predict.csv](data/B/predict.csv). 每块五种换组规模，共2000块，预测和观测分列。 |
| [D](data/D) | Cluster recovery and shuffled controls, 128 blocks. 三类站点共用128块，含聚类与打乱对照。 |
| [M](data/M) | Two sets of 256 blocks with sequences of 64 jobs. Compact inputs support score replay. 两批各256块，每条工作序列64项，另附复算输入。 |
| [TWO](data/TWO) | Two archives, 43 possible histories and two runs of 128 balanced blocks. 两份档案、43种观察史和两轮各128个平衡块。 |
| [PUSH](data/PUSH) | 88 historical pairs and rotated FetchPush jobs. 88对旧工单与多种旋角下的仿真推块。 |
| [E](data/E) | Erasure and shuffled links at 20 simulated stations. 20个仿真工位的抹除与打乱对照。 |
| [F](data/F) | 32 stations, each with 64 feedback and 64 held-out jobs. A, B and C are measured on common starts. 32个工位各有64件反馈任务和64件验收任务，三种推法共用起点。 |
| [G](data/G) | Conservative switching at 32 separate stations. 另32个工位上的保守切换。 |
| [Q](data/Q) | 20 stations under several command delays. 20个工位在多档指令延迟下重复测量。 |
| [I](data/I) | Pen rotation with two friction regimes, 128 simulated releases. 两档摩擦共用128个转笔仿真开局。 |
| [S](data/S) | Post-contact choices and paired continuations, 128 releases. 128个开局的接触后选择及两套后续动作。 |
| [L](data/L) | Delay compensation with 24 release seeds across three conditions. 三种延迟共用24个落笔种子。 |
| [U](data/U) | Drone simulations, two layouts with 24 and 32 evaluation seeds. Flight traces, decisions and estimates are separate. 两种无人机布局的验收种子分别为24和32个，分列飞行轨迹、决策和估计。 |
| [K](data/K) | 24 paired two-arm scenes in holdout. The confirm folder is separate. 双臂任务主验收有24对场景，另有独立确认批次。 |
| [R](data/R) | 16 panels of seven object offsets. 16组物体定位场景，每组七种偏差。 |
| [W](data/W) | Eight calibration shots per table on 24 tables. 24张滑盘桌，每桌八次校准。 |
| [J](data/J) | Endpoint calibration on 16 tables. 16张滑盘桌的落点校准与配对结果。 |
| [O](data/O) | Trial questions on 64 new tables. Use jobs, routes and trials together. 64张新桌的试球问题，联合读取逐球记录、动作表和试球距离。 |
| [T](data/T) | Puck control on 16 high-lag and 10 natural-start tables. 16张高延迟桌和10张自然开局桌的滑盘控制。 |
| [H](data/H) | Choosing a second shot on 36 tables. Six-table estimates are separate. 36桌的第二杆选择，另列六桌估计。 |
| [X](data/X) | One-bit feedback in six settings with 128 opening shots each. The distance comparison adds eight settings. 一位反馈有六种条件，每种128个首杆。距离对照另有八种条件。 |
| [V](data/V) | Simulated clicks on 512 streams per condition. Isolated pairs are selected retrospectively. 各条件512条模拟点击流，单次分叉子集由事后筛选得到。 |
| [SHOGI](data/SHOGI) | Derived score and move comparisons. 将棋的评分和选招差异。 |
| [N](data/N) · [P](data/P) | Generated shogi positions and teacher errors across 128 and 64 batches, respectively. 两批自生成将棋局面与教师误差，分别按128和64个批次分析。 |
| [Y](data/Y) | Path planning on 300 jobs on held-out maps and 216 new jobs on familiar maps. 新地图300单，熟悉地图的新任务216单。 |
| [ARC](data/ARC) | Checks on puzzle 5545f144 and controlled transformations. 题目5545f144及受控变换的检查摘要。 |

## Reading the records · 读数

In B, a mask bit set at position j means the learner chose B on input j. The first trial input is excluded from the one-trial score. The denominator is 15 inputs times 16 independent test batches, each with 128 requests. The resampling unit is the block. Keep site labels, future outcomes and true partitions out of learner inputs.

B的掩码第j位为1，表示在输入j选择策略B。一次反馈后的得分排除试过的输入，其余15种输入各有16批独立请求，每批128次。按历史块重抽。站点标签、未来结果和真实分组只用于评分。

W and J supply the 40 reference tables for O. Keep these separate from O's 64 evaluation tables. In O, S and T mean a direct strike and a tap followed by a strike. Endpoint distances in trials.csv are in metres. Each method chooses a stroke for each of 80 cells. For paid performance keep the first 96 minus the number of trials in each table's job order. A hit requires a final distance below 0.05 m. The 58 tables where both probes miss form a subset of the 64.

W与J构成O的40张参考桌。O另有64张验收桌。S表示直接击球，T表示先轻推再击。trials.csv中的距离单位为米。程序给80个格子各选一种打法。每桌从96次机会里扣除试球次数，再按原顺序取相应数量的工作球。末帧距离低于0.05米算成功。两杆试球都失败的58桌是64桌的子集。

PUSH supplies the historical jobs for E, F and G. In F, columns A, B and C count steps on target out of 50. Af, Bf and Cf indicate final success. Resample stations, keeping jobs and methods paired. For V, decode an action string one character per display. Interpret each character in base 18. Integer division by 9 gives the click and dividing the remainder by 3 with integer division gives the chosen option.

PUSH的旧工单供E、F和G使用。F中A、B、C表示50步中的达标步数，Af、Bf、Cf记录末帧是否到位。按工位重抽，保留工单和方法的配对。V的动作串每个字符对应一次展示，按十八进制读数。数值整除9得到点击位，余数再整除3得到所选动作。
