# Falkenauer bin packing

Use Python 3 and a C++17 compiler. Obtain `binpack1.txt` through `binpack8.txt` from [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/) and put them in `data/`. Run here in a fresh working copy.

```sh
shasum -a 256 -c SHA256SUMS
c++ -std=c++17 -O3 pack.cpp -o solver
python3 -B cases.py test | ./solver 85 2 > test.txt
python3 -B check.py test
```

The evaluation takes indices 04 through 19 from each file. The parser scales item sizes and capacities by ten and shuffles the input deterministically. Both searches start from best-fit decreasing. Each gets a target of 85 ms of CPU time per instance. The search checks the clock between attempts, so elapsed time and final bin counts can vary with the machine. The checker validates capacity and item conservation, writes `test.csv` and counts solutions at the volume bound.
