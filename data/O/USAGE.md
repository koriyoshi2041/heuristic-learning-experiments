# What to measure on a miss

Run from the repository root with Python 3 and NumPy. Two practice shots each yield one bit. The first reports a direct shot within 10 cm, the second a two-part shot within 8.5 cm. The scoring radius remains 5 cm. A value exactly on a threshold falls outside. The receiver stores four maps of 80 cells. In the commands below, the last two arguments are the absolute lateral component of the corrected unit direction and the initial target distance in metres.

~~~sh
python3 -B data/O/verify.py
python3 -B data/O/deploy.py 00 0.2479828738677177 0.6827235337618743
python3 -B data/O/deploy.py 01 0.2479828738677177 0.6827235337618743
python3 -B data/O/anchors.py
~~~

The last two inputs describe the same start. The route changes from a direct shot to a tap followed by a strike. See [the paired replays](../../figures/gallery/two-probes.svg). The four rows in endpoints.csv identify both practice measurements and one illustrative target per table. The separate anchor.csv panel contains the two fixed targets on all 64 tables. The 6,144-slot comparison uses trials.csv, routes.csv and jobs.csv only.
