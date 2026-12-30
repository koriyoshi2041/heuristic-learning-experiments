# Building one tower

All 88 held-out IPC 2000 Blocks World tasks specify one complete goal tower and allow unrestricted space on the table. A block already on the right support may need to move if the chain beneath it is wrong. Preserving all initially correct support relations solves 41 tasks. The other 47 require breaking one of those relations.

Run `python3 -B check.py` for a score audit. A* counting all blocks outside the stable bottom prefix finds shortest plans on 73/88 tasks. Charging one extra move for blocks that must temporarily leave their position yields 88/88 under the same 2,500-expansion limit. Total expansions fall from 59,358 to 3,893. Directed clearing also reaches every lower bound. The table counts a pick and placement together as one move. Work counts expansions for search and executed moves for greedy policies. GN1 clears a random available obstruction. GN4 keeps the shortest of four such runs.

For optional exhaustive checks with two to six blocks, use `python3 tower.py small`. For the held-out run, obtain [typed Blocks World instances](https://github.com/potassco/pddl-instances/tree/cf19edf7c53d1540ddbb396c642595e0926ee552/ipc-2000/domains/blocks-strips-typed) separately as `pddl/instance-ID.pddl` and run `python3 tower.py evaluate`. It saves fresh output to evaluate.csv and evaluate.jsonl.
