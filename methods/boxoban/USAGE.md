# Boxoban Hard

Use Python 3 and a C++17 compiler. Obtain the four [Boxoban Hard](https://github.com/google-deepmind/boxoban-levels/tree/master/hard) files from the dataset provider. Save `000.txt` through `003.txt` as `data/hard000.txt` through `data/hard003.txt`. Run here in a fresh working copy.

```sh
shasum -a 256 -c sources.sha256
c++ -std=c++17 -O3 solve.cpp -o solve
mkdir logs
for mode in 0 1 2 3; do
  cat data/hard00[0-3].txt | ./solve "$mode" 300 > "logs/hard$mode.txt"
done
cat data/hard00[0-3].txt | ./solve -1 120000 > logs/hardlocked.txt
cat data/hard00[0-3].txt | ./solve 3 120000 > logs/hardfull.txt
python3 -B verify.py
python3 -B turning_point.py
```

Each line records the zero-based index in file order, expansion count and path. Uppercase moves push boxes. A dash marks an unsolved puzzle. The four 300-expansion variants use Manhattan matching, reverse push distances, additional deadlock tests and a side-aware distance estimate respectively. In the larger budget comparison, mode −1 locks boxes on targets and mode 3 allows moving them again. The replay checks every solution. The last command examines the state after move 36 of puzzle index 236.
