# Cache replacement on access traces

Run `python3 -B check.py` to compare six public traces at 27 trace–capacity combinations. Entries count misses from a cold start. The offline MIN reference sees future requests. The online rules receive one object ID at a time and must admit each miss. Reuse rewards spaced visits. Decay discounts recent bursts. Blend estimates the relative frequency of short and medium gaps and was tuned after inspecting this panel. Treat its comparison as exploratory.

On Glimpse at capacity 1,000, ARC incurred 4,733 misses and Decay incurred 3,813. Over the full panel Decay incurred 14,544,487 misses compared with 12,584,356 for ARC. Averaging each row's rate gives equal weight to each trace–capacity combination.

Obtain [cache2k traces](https://github.com/cache2k/cache2k-benchmark/tree/738948d580e757377e755f0c3bfa2ac8f818ffcd/traces/src/main/resources/org/cache2k/benchmark/traces) separately. Build with `c++ -O3 -std=c++17 cache.cpp -o cache`. Supply a binary stream of native unsigned 32-bit object IDs via standard input and positive capacities as arguments, e.g. `./cache 500 1000 2000 < request_ids.bin`.
