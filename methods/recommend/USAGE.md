# Which alternative gets checked next?

Compile the fixed-budget simulator with C++17. The outputs are synthetic. Run in this directory using a new destination and Python with NumPy. The second command simulates one stream. Change the count from 1 to 512 for the complete panel. Results can depend on the standard library's random sampling implementation.

~~~sh
c++ -O3 -std=c++17 -fno-fast-math run.cpp -o run
mkdir example && ./run example 61000 1 0 A2 S160 Global W500 D500 H800
python3 -B score.py example
~~~

The simulator writes worlds, actions and the trace of the first stream. The scorer reconstructs the recorded responses and decisions. For the published panel, see [the paired data](../../data/V) and run [the read-only comparison](../../checks/paired.py) from the root. Effects of a single click condition on pairs selected after the run. Time to first encounter and time to sustained use refer to the full streams.
