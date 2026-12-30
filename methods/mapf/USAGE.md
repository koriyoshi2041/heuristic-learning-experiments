# Multi-agent path finding

Use Python 3 and a C++17 compiler. Obtain the map and scenario archives from [Moving AI](https://www.movingai.com/benchmarks/mapf/index.html). Save them as `zip/map.zip`, `zip/scen-random.zip` and `zip/scen-even.zip`. Leave the archives compressed. Run here in a fresh working copy.

```sh
shasum -a 256 -c sources.sha256
python3 -B prepare.py
c++ -std=c++17 -O3 pp.cpp -o pp
mkdir logs
./pp 4 240000 logs/fresh.paths < raw/fresh.txt > logs/fresh.csv
python3 -B judge.py fresh
```

The input uses scenario files 6 through 11 for both distributions on eight maps. The driver runs nine orderings. Use `s_repair`, `volume` and `risk` for the comparison in the supplement. Match rows by map, scenario type, scenario ID, vehicle count and method. The first attempt and eventual success have separate columns. A failed vehicle moves to the front on retry under these three rules. The judge checks the shared budget of 240,000 expansions per job and validates paths, including occupancy after arrival.
