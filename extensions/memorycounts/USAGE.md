# How much should one failure change the planning order?

Two independent training histories each span 64 generated maps. Within a priority group, the score for a vehicle combines route length with 14 binary features. When planning fails, the program compares the failed vehicle with up to eight earlier vehicles in its group. Each weight is four times the accumulated feature difference divided by eight plus the group's observation count. More observations damp subsequent changes.

Run `python3 -B check.py` to recover both starting score functions from the supplied statistics and compare matched outcomes. Each run uses 48 new maps. The first two jobs per map provide feedback. Eight additional jobs test the policy without updating it. Treat each map as one unit. First-pass completion and eventual completion after retries are separate columns.

On B and D, fresh programs went from 243 and 230 first-pass successes to 227 and 214 out of 384 after two jobs. Experienced ones went from 236 and 227 to 248 and 235. Keeping their starting scores and assigning 64 prior observations to each group also yielded 246 and 233. This control isolates how much a failure changes a priority score.

The tables distinguish work from evaluation (read). The suffixes 0, 2 and once mean zero, two and one feedback jobs. Old and new identify the starting policy. Erased, constant and swapped keep the experienced policy's initial scores and receive the same teaching jobs and outcomes, with counts reset to zero, fixed at 64, or exchanged across groups. Autonomous chooses its own teaching order with reset counts. Given and newConstant start fresh with supplied counts. D also includes fixed planning orders. The source implements the weight updates. These tables support scoring without regenerating maps.
