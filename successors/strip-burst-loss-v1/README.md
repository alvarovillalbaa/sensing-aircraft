# Contiguous capture losses in the cross-track strip model

The [distinct-view study](../strip-distinct-views-v1/README.md)
requires both edges to remain covered and every consecutive
surviving pair to meet its overlap and actual-baseline constraints.
With at most k losses, a possible first survivor may have any of
the first k+1 indices. Each such constraint can be forced by
one prefix burst. The same holds for last survivors and suffix
bursts. For any possible pair of consecutive survivors, the
missed indices between them form one contiguous burst of length
at most k. These edge and pair sets are therefore identical
under one burst and arbitrary losses. This equivalence uses the
scheduled indices as the drift clock, including missed captures.

The successor retains the previous 36 hypothetical layout-camera
pairs, 10% slope, 1 m absolute error, 0.5 m per-pass drift and
the 5, 10 and 20 m actual baselines. With three or four missed
captures, the offset difference across the longest surviving
gap is already capped at 2 m. The existing certified component
layout under that offset bound supplies the residue-class lower
bound. The distinct-view solver then checks the remaining count
range using outer and inner position grids and keeps unresolved
intervals where present.

This study concerns local geometric checks in a civilian terrain
model. Calibrated positioning and image reconstruction require
their own evidence.

```sh
python3.12 -B successors/strip-burst-loss-v1/run_burst.py replay --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
python3.12 -B successors/strip-burst-loss-v1/run_burst.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
