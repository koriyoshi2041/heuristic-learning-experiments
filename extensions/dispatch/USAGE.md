# Online delivery batching

One simulated rider can carry up to three orders from one restaurant. At each departure the policy sees the clock and the orders ready for dispatch. The `reorder` baseline takes the oldest three and optimizes their visit order. The `flow` policy considers ordered subsets of the first eight. It balances timely deliveries against travel time and includes the oldest ticket once it has waited 35 minutes.

Run `python3 -B check.py` to check the policy and simulator hashes and compare all seven policies on matched shifts. Each row contains a seed, policy, total orders (`n`), on-time deliveries (`ok`), lateness, maximum waiting time, distance, trips and finish time. Times are in minutes. The small split includes the full-information optimum. Compute rates over orders and retain shifts as the pairing unit.

On 80 regular shifts (1,629 orders), reorder delivered 1,091 on time and flow delivered 1,312. On 80 peak shifts the latter delivered 1,074 of 2,432 on time. Optional fresh simulation with `python3 run.py test`, `python3 run.py peak` or `python3 run.py small` writes a separate output directory. The scripts use only the standard library.
