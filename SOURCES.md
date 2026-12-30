# Sources and dependencies · 来源与依赖

The offline checks use the measurements in this repository. Original tasks and simulation assets are available from the upstream projects under their own terms. Use the command and version in each linked experiment when replaying a study.

离线检查读取仓库内的测量记录。原任务和仿真素材从下列上游项目按各自条款取得。运行新仿真或搜索时，以各实验说明中的版本和命令为准。

| Task · 任务 | Source · 上游来源 | Reproduction · 复验 |
|---|---|---|
| Dual arms · 双臂 | [11M-ACT](https://github.com/rippuzzle/11M-ACT/tree/8533bf30343477ed0408229fa8af19685395bbd8) · [Challenge](https://x.com/Trinkle23897/status/2137792253796175998) | [Program, assumptions and simulator](five/USAGE.md) |
| Puck, block and dexterous hand · 滑盘、推块与灵巧手 | [Gymnasium Robotics](https://github.com/Farama-Foundation/Gymnasium-Robotics) · [MuJoCo](https://github.com/google-deepmind/mujoco) | [First tap](methods/tap/USAGE.md) · [Corrections](methods/push/USAGE.md) · [Adroit](extensions/adroit/USAGE.md) |
| Pen · 转笔 | [Unitree task](https://x.com/UnitreeRobotics/status/2137506962111955271) · [Simulator](https://x.com/Trinkle23897/status/2137789994047852852) · [Friction](https://x.com/wangyenjen/status/2137843913046343695) | [Measured releases](data/I) · [Changing friction](extensions/pen_switch/USAGE.md) |
| Flight · 飞行 | [LSY Drone Racing](https://github.com/learnsyslab/lsy_drone_racing/tree/b68b703351f7c964197a1bf8e2d871dc7079674e) | [Waypoint changes](extensions/drone/USAGE.md) · [Flight diagnosis](data/U) |
| Locomotion · 运动控制 | [Control Suite](https://github.com/google-deepmind/dm_control) · [Gymnasium](https://github.com/Farama-Foundation/Gymnasium) | [Recovery](methods/quadruped/USAGE.md) · [Swimmer](extensions/swimmer/USAGE.md) |
| Manipulation and transport · 操作与协作 | [Meta-World](https://github.com/Farama-Foundation/Metaworld) · [VMAS](https://github.com/proroklab/VectorizedMultiAgentSimulator) | [Manipulation](extensions/metaworld/USAGE.md) · [Transport](extensions/transport/USAGE.md) |
| Games and puzzles · 博弈与谜题 | [Shogi evaluator](https://github.com/01554/overflow618byte_shougi_ev/tree/56cbf55278c87685d663953535facd83d054e9cb) · [ARC Prize](https://arcprize.org/) | [Shogi scores](data/SHOGI) · [ARC data sources](extensions/arc/USAGE.md) |
| Navigation · 导航 | [MiniGrid and BabyAI](https://github.com/Farama-Foundation/Minigrid) · [Boxoban](https://github.com/google-deepmind/boxoban-levels) · [Moving AI](https://www.movingai.com/benchmarks/mapf/index.html) | [MiniGrid](methods/minigrid/USAGE.md) · [BabyAI](methods/babyai/USAGE.md) · [Boxoban](methods/boxoban/USAGE.md) · [Routes](methods/mapf/USAGE.md) |
| Optimization · 优化 | [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/info.html) | [Bin packing](methods/packing/USAGE.md) · [Graph and scheduling tasks](extensions/optimization/USAGE.md) |

Other benchmarks and input formats are linked in the [experiment index](EXPERIMENTS.md). Use a separate environment for each simulator. Offline evaluation scripts assume that Python assertions are enabled.

其他测试基准及输入格式见[实验索引](EXPERIMENTS.md)。建议为各仿真器单独建立环境。离线核查依赖Python断言。
