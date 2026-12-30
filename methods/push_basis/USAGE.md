# Which corrections can a small controller learn during a push?

Run `python -B check.py` here with Python 3.11 and NumPy. The analysis pairs three starting states per simulated FetchPush station, each run in ordinary conditions and under five combinations of delay, rotation, gain, drift, shear or reversal. It uses 30,000 paired bootstrap samples of 28 stations.

The controller first estimates command delay from the initial lift. As the arm moves above the block, it infers the action actually executed from hand displacement. It updates an affine model of this discrepancy and inverts the model to compensate on the next command. Each push starts with an empty estimate.

We derived the correction directions from 80 calibration stations with separate rotations, gain changes and translations. A singular value decomposition gives two leading directions for rotation and isotropic gain. The next two cover translation. The controller fits only the coefficients of the retained directions. The random controls each use four orthonormal directions in the same six-dimensional space.

On the 420 disturbed pushes, delay prediction alone (`rank0`) finished 213 in range. Two calibrated directions gave 321, four gave 337 and the unrestricted six gave 345. Four random directions gave 268 in the original draw and 201 to 244 in four follow-up draws. The two-direction method and each random control finished 82 of 84 ordinary pushes. The four-direction method finished 81.

The primary measure is time in range. Four calibrated directions gained 5.45 steps (95% interval 4.02 to 6.87) over the original random draw and 7.09 (6.00 to 8.07) over the five-draw average. The station intervals condition on the sampled directions. The table also includes the uncorrected arm (`base`, 129/420), the direct matrix update (`matrix`, 320/420), and dedicated rules for the four known disturbances (`hand`, 357/420).

## Optional simulator replay

This directory uses the shared [FetchPush controller and setup](../push/USAGE.md). Keep both directories side by side. With a fresh Python 3.11 environment run

```sh
python -m pip install -r ../push/requirements.txt
python -B replay.py --stations 1 --out sample.csv
python -B replay.py --stations 28 --out full.csv
```

Output files are created exclusively. Match rows to `measurements.csv` by station, start, condition and method. The signature fingerprints the initial observation and goal. Each push lasts 50 steps of 40 ms. The `steps` column counts steps within the 5 cm target radius and `end` indicates success at the final step. Contact dynamics can vary across numerical environments.
