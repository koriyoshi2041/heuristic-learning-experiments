# Experiment index · 实验索引

[Paper panels · 论文各组数据](DATA.md) · [Seven additional comparisons · 七项补充对照](supplement/README.md) · [Five robot tasks · 五项双臂实验](five/USAGE.md)

[Matched and shuffled corrections · 纠偏方向](methods/push_directions/USAGE.md) · [Calibrated directions · 动作校准](methods/push_basis/USAGE.md) · [Search comparisons · 搜索](figures/gallery/search.png) · [First and final success · 首次与末帧](figures/gallery/reach_and_finish.png)

Each link below opens a study with its input, comparison and scoring unit. From its directory run python3 -B check.py for the offline check. Repeated runs on one instance remain paired. The tasks use different budgets and success criteria. See [Sources](SOURCES.md) for external assets.

以下链接分别给出输入、对照和计量单位。进入对应文件夹后运行 python3 -B check.py 即可离线核对。同一题的重复运行配对分析。各任务有各自的预算和成功标准。外部素材见[来源说明](SOURCES.md)。

## How movement changes · 怎样改进动作

- [Timing, braking and balance · 摆杆、平衡与制动](extensions/classic_control/USAGE.md)
- [Gait and recovery · 步态与恢复](extensions/locomotion/USAGE.md)
- [Steering a two-joint swimmer · 游泳时感知朝向](extensions/swimmer/USAGE.md)
- [A hand that keeps a grasp · 灵巧手抓握](extensions/adroit/USAGE.md)
- [Fetch arm control · 机械臂反馈](extensions/fetch/USAGE.md)
- [Holding a result after first contact · 首次达标与末帧保持](extensions/metaworld/USAGE.md)
- [Cooperative box transport · 多机器人搬箱](extensions/transport/USAGE.md)
- [Updating waypoints for a frozen drone pilot · 固定飞行策略与实时航点](extensions/drone/USAGE.md)
- [Speed selection from visible road · 根据前方道路调速](extensions/racing/USAGE.md)

## What to measure · 观察什么

- [Choosing among closely related grips · 转笔动作库](extensions/pen_library/USAGE.md)
- [Recognizing a contact change while spinning · 旋转中识别摩擦变化](extensions/pen_switch/USAGE.md)
- [What survives when the joint offsets are removed? · 区分转笔动作中各关节的作用](extensions/pen_offsets/USAGE.md)
- [Choosing when to smooth a pen-spinning motion · 从手指运动判断何时平滑转笔动作](extensions/pen_load/USAGE.md)
- [Picking a diagnostic hammer trial · 选择能区分两种读数的锤击](extensions/hammer_cues/USAGE.md)
- [Reusing an aiming boundary on nine tables · 复用九张球桌上的角度分组](extensions/slide_grouping/USAGE.md)
- [Four shots on a new surface · 试球与接触模型](extensions/slide_surface/USAGE.md)
- [Recovering translation accuracy · 平移数字再居中](extensions/digits/USAGE.md)
- [Allocating a character budget · 按需读取字符](extensions/langid/USAGE.md)

## What to learn from the next observation · 如何利用下一次观察

- [Which queued job should run next? · 主动选取下一个工单](extensions/activecache/USAGE.md)
- [Cache replacement on access traces · 真实访问流中的替换规则](extensions/cache/USAGE.md)
- [Retesting a neglected option · 重新试用冷门选项](extensions/bandits/USAGE.md)
- [How much should one failure change the planning order? · 用历史样本量决定更新幅度](extensions/memorycounts/USAGE.md)
- [Learning the order of grid transformations · 预测格子变换的尝试顺序](extensions/panels/USAGE.md)

## How a solution is checked · 怎样检验解法

- [Task-specific ARC solutions · 按题开发的网格和游戏程序](extensions/arc/USAGE.md)
- [Building one tower · 搭塔中的暂时移动](extensions/blocks/USAGE.md)
- [Allowing a temporary retreat · 滑块谜题中的后退](extensions/traffic/USAGE.md)
- [Fifteen puzzle · 十五数码](extensions/puzzle15/USAGE.md)
- [Reaching 24 with four cards · 逆向搜索二十四点](extensions/game24/USAGE.md)
- [Expert Minesweeper · 扫雷中的全局计数](extensions/minesweeper/USAGE.md)
- [Completing a candidate clique · 补全植入的团](extensions/cliques/USAGE.md)

## Which decision to make first · 先做哪个决定

- [Is a parked vehicle blocking every route? · 停车与通路](extensions/roadpriority/USAGE.md)
- [Online delivery batching · 带时限的合单派送](extensions/dispatch/USAGE.md)
- [Preserving promising route segments · 车辆路径和旅行商](extensions/routes/USAGE.md)
- [Choosing among feasible bins · 在线装箱](extensions/packingonline/USAGE.md)
- [When to spend reserved capacity · 根据余量修正装箱预估](extensions/forecast/USAGE.md)
- [Joint reinsertion for single-machine scheduling · 单机作业拖期](extensions/tardiness/USAGE.md)
- [Graph and scheduling experiments · 团、着色、作业调度、覆盖、选址与最大割](extensions/optimization/USAGE.md)

## Learning what to inspect


- **Choosing the next job · [activecache](extensions/activecache/USAGE.md).** A cache can learn while it serves requests. After two ordinary jobs, choose a queued input on which the current explanations disagree most. Two batches each paired 768 streams across eight environments. After six jobs, the active schedule saved 0.662 and 0.603 misses per 128 requests on eight unseen types compared with arrival order. The first six jobs cost more. With 16 subsequent batches included, expected savings were 5.85 and 5.52 misses. After eight jobs the two schedules had learned almost equally well.
- **Retesting an unpopular option · [bandits](extensions/bandits/USAGE.md).** A recommendation can improve while nobody sees it. Discount old observations of neglected options before testing them again. Across six schedules × 128 seeds × 20,000 steps, mean regret was 336.7 with sliding-window Thompson sampling, 239.6 with global resets and 180.8 with adaptive retesting. Most of the gain came from the hidden improvement on P0. The adaptive method beat global resets in 317 of 768 runs. Global resets did better when all options changed together.
- **Reading enough to decide · [langid](extensions/langid/USAGE.md).** Every ten characters, stop if the leading language has two more pattern matches than its nearest rival. At an average of 26.04 characters on 7,000 external messages, this classified 6,133 correctly (87.61%). A randomized fixed-length prefix matched to that budget reached 78.61% in expectation. A script-aware control reached 83.20%. The archive gives aggregate counts and expected mixture scores.
- **Preserving a signal · [digits](extensions/digits/USAGE.md).** Translations disrupt a small classifier. Align the image's intensity centroid before classification, keeping the classifier fixed. Across 10,000 MNIST digits, the 147-byte model classified all four two-pixel translations correctly on 5,009 digits directly and 9,518 after centering. The 154-byte model went from 5,265 to 9,506. Centering code is extra.
- **Choosing speed from visible road · [racing](extensions/racing/USAGE.md).** A simulated car can steer well and still miss its deadline. Accelerate only when the road ahead remains clear and the wheel is nearly straight. In 1,000 simulator steps the fixed-speed controller finished 17 of 24 paired tracks, the adaptive controller 24. Only the latter drove the additional 76 tracks, finishing 99 of 100 overall.
- **Separating scans from bursts · [cache](extensions/cache/USAGE.md).** Space out credit for repeated reads so that a rapid burst and a later revisit have different effects. On Glimpse at capacity 1,000, ARC missed 4,733 times and Decay missed 3,813. Across all 27 trace–capacity pairs from six traces, Decay incurred 14,544,487 misses versus ARC's 12,584,356. The subsequent Blend rule used feedback from this panel and incurred 12,528,617.

## What a program can carry forward

- **Ranking a transformation · [panels](extensions/panels/USAGE.md).** Two grid demonstrations can support several orientations. Fit a ranker on successes from 1,280 synthetic puzzles, then test 40 unused combinations of transformation and operation with three puzzles each. After a common first guess and one more attempt, the ranker solved 119/120, center of mass 86 and shuffled history 91. A hand-written regional density comparison solved 120. All policies eventually solved every task within 32 attempts.
- **ARC puzzles and games · [arc](extensions/arc/USAGE.md).** The public grid puzzles received task-specific programs. The exact-match tables cover 400/400 and 120/120, with six common IDs. In puzzle 5545f144 the correct endpoint stayed fixed. Checking when each intermediate frame should occur rejected six reordered sequences and six reversed arrows. The original rule accepted all twelve. These are controlled changes to three demonstrations. Separate game-specific policies cleared 183 levels in 25 public ARC-AGI-3 games in 6,449 actions, compared with 17,135 SDK reference actions. Seeds 17 and 1009 repeat seed 0's levels.
- **Remembering how much evidence accumulated · [memorycounts](extensions/memorycounts/USAGE.md).** When a car cannot find a path, change the priority weights in proportion to its feature differences from earlier cars. Divide by the number of observations plus eight. On two independent panels of 48 new maps × eight tests, two feedback jobs moved a fresh planner from 243 to 227 and 230 to 214 first-pass completions. A planner trained on 64 maps moved from 236 to 248 and 227 to 235. Keeping its starting scores and assigning each group 64 prior observations also gave 246 and 233. Much of the benefit was in damping updates.
- **Reserving room for passage · [roadpriority](extensions/roadpriority/USAGE.md).** Temporarily turn all goals into walls to identify which vehicles would lose access. Schedule those vehicles first. On 200 jobs across ten maps, longest-first with failed-vehicle retries solved 154 on the first pass and 173 overall. The reachability rule solved 184 and 198. An equal-size distance-based priority group, tested retrospectively, solved 136 and 194. Two warehouses accounted for 23 of the 25 extra final successes over longest-first. These differ from the 96 fresh scenarios in the paper.
- **Parking intervention · [roadpriority](extensions/roadpriority/USAGE.md).** A parked vehicle on a shortest path may still leave a detour. Test whether removing its cell disconnects the route. All methods solved the same 2,160 controlled cases. Staying put until failure cost 1,078,922 expansions. Protecting a chosen shortest path cost 526,164 and made the parked vehicle leave 1,080 times. Checking connectivity cost 363,985 and required 197 departures.

## What search can see in advance

- **Building one tower · [blocks](extensions/blocks/USAGE.md).** A block can sit on its correct support while the support still needs to move. Charge an extra move for each obstruction that must come off first. With a 2,500-expansion budget per problem, A* counting unfinished blocks found shortest plans on 73/88 held-out tasks. Adding the extra moves reached 88/88 and reduced total expansions from 59,358 to 3,893. Directly clearing obstacles above the next block and its support also achieved every lower bound.
- **Allowing a retreat · [traffic](extensions/traffic/USAGE.md).** Of 560 difficult sliding-block puzzles, 547 required moving the target away from the exit. Banning that move and retrying after failure used 2,187,888 expansions. An early obstruction test reduced that to 2,067,153. Allowing retreats from the start took 1,763,416 and achieved all reference lengths. The same ordering of costs held on 1,200 ordinary puzzles.
- **Fifteen puzzle · [puzzle15](extensions/puzzle15/USAGE.md).** Precompute the cost of moving groups of tiles together and take the strongest lower bound across several partitions. Under four million expansions per board, linear-conflict IDA* solved 52/100 Korf puzzles and 60/100 generated puzzles. One partition plus its transpose solved 87 and 88. Three plus their transposes solved 100 and 98. Precomputation is separate.
- **Minesweeper · [minesweeper](extensions/minesweeper/USAGE.md).** Neighbor counts can admit many local arrangements. Combine components subject to the number of mines still unaccounted for. On 1,000 matched expert boards, bounded least squares won 459 and this enumeration policy won 525. Adding an information preference won 483. Board seeds are paired and computation cost varies.
- **Arithmetic reachability · [game24](extensions/game24/USAGE.md).** Working backward from 24 can reveal a necessary fraction. Keeping ten promising first moves solved 1,289 of 1,362 tasks. Integer-only reverse search solved 1,346. Exact fractions recovered all 16 remaining tasks. Every method using reverse search solved the common subset of 100, which omits all 16.
- **Completing a clique · [cliques](extensions/cliques/USAGE.md).** A projection can identify most of a clique. Search the entire graph for vertices connected to every selected member. Across 16 matched seed families × six intermediate mixtures with 620 vertices, local search recovered 26/96 planted cliques, restricting selection to the projected shortlist recovered 52 and full completion recovered 78. On a separate 72 graphs with 700 vertices, local search recovered 32 and full completion recovered 49. Each solver targeted 180 ms CPU.

## Allocating limited resources

- **Dispatching orders · [dispatch](extensions/dispatch/USAGE.md).** Leaving an order at the restaurant can make a later trip much shorter. Optimize the bundle as well as the drop-off order, scoring timely deliveries against round-trip duration and making the oldest ticket mandatory after 35 minutes. Over 80 regular simulated shifts, reordering the oldest three delivered 1,091/1,629 on time, flexible pooling 1,275 and the age-aware flow rule 1,312. The flow rule delivered 1,074/2,432 on time on 80 peak shifts.
- **Online packing · [packingonline](extensions/packingonline/USAGE.md).** Prefer consuming redundant residual capacities and discourage creating repeated gaps. With the same feasible-bin interface on 12 synthetic streams of 5,000 items, the FunSearch rule used 24,301 bins and the frequency rule 24,273. Nine streams improved and three tied.
- **Packing with a forecast · [forecast](extensions/forecast/USAGE.md).** Relax the acceptable gap as the predicted end approaches. On 24 streams of 5,000 items, static tolerance used 2,017.08 bins on average. An accurate forecast used 2,008.71, a 20% underestimate 2,025.96. On 16 separate streams of 3,000 items, also monitoring available space cut average usage under the short forecast from 1,215 to 1,212.31. Accurate forecasts favored the original rule.
- **Vehicle routing · [routes](extensions/routes/USAGE.md).** Keep well-formed routes and repair selected groups of customers. At 6,000 × customers² candidate checks on 47 held-out CVRPLIB instances × three seeds, the savings and local search baseline reached 60/141 optima, repair reached 96. Mean gaps fell from 0.694% to 0.158%.
- **Traveling salesperson · [routes](extensions/routes/USAGE.md).** Reconnect four route segments while preserving their interiors. At 240 × cities² candidate checks on 27 held-out instances × three seeds, multistart local search, classic double bridge with 2-opt and the extended rule reached 16, 42 and 43 optima out of 81. The classic perturbation accounts for most of the gain.
- **Single-machine scheduling · [tardiness](extensions/tardiness/USAGE.md).** Move one to four jobs together and use dynamic programming to interleave them with the remaining jobs. Compared with random insertions and swaps over 125 instances × three seeds, joint reinsertion won 237 times, tied 89 and lost 49. Total penalties fell from 82,012,210 to 81,896,048 under 2,048 scoring equivalents per run.
- **Graph structure · [optimization](extensions/optimization/USAGE.md).** Screening vertices by how uniformly outsiders connect to a candidate clique increased DIMACS reference hits from 84 to 101 across 34 graphs × three relabelings. Exploiting board symmetries in graph coloring increased hits over TabuCol from 62 to 71 across 44 graphs × three seeds. The square queen subset contributed 18 versus 30 hits out of 36.
- **Job shops · [optimization](extensions/optimization/USAGE.md).** To start downstream machines sooner, favor jobs that can finish upstream stages quickly and need substantial downstream work. Across 82 instances × three seeds at 16,384 evaluations each, plain N5 tabu search averaged 5.83% above the benchmark. Restarting near the best schedule achieved 5.40%. Adding the stage rule achieved 4.01%.
- **Set cover and facility location · [optimization](extensions/optimization/USAGE.md).** For each uncovered requirement, screen out disproportionately expensive sets before repairing a candidate. On 22 instances × three seeds, reference hits increased from 31 to 44 at 60 ms per run. For p-median, update the layout after each improving site swap. Across 32 instances × three seeds, reference hits rose from 64 to 74 at 45 ms. Both methods hit the reference on all 36 uncapacitated facility trials.
- **Maximum cut · [optimization](extensions/optimization/USAGE.md).** Combine two partitions one disagreement component at a time. On 15 Gset graphs × five seeds at 70 ms each, the mean gap to published scores went from 1.319% with relaxed tabu search to 1.219%. The difference is small, with 38 wins, 10 ties and 27 losses.
