# Exact strip counts with drifting offsets and missed captures

The [shared-offset study](../strip-shared-offset-v1/README.md)
models a single common navigation bias plus individual jitter.
This study bounds the absolute offset of every scheduled pass
by the same radius e and allows the offset to change by at most
d per scheduled index. Up to k captures may be missing. Fixed
nominal centers are sorted and may repeat a lane. Lost captures
remain in the index clock. The camera, terrain and overlap
conditions are inherited without changing the map coverage test.

Two error values j indices apart can differ by at most
min(j d, 2e). Every pair satisfying that bound extends to a
valid full error sequence by linear interpolation across the
gap and constant continuation at its ends. The forward
overlap uses the largest right offset for each left offset t.
That offset is min(e, t + min(j d, 2e)). The inherited terrain
limit increases with the absolute left position, so the part
of the minimization beyond saturation contributes only its
left endpoint. With D = min(j d, 2e), the exact forward bound
is x − D + min(F(u)−u) over [x−e, x+e−D]. Reflection gives
the second overlap condition. This pair projection agrees with
the shared-offset model at common radius e−D/2, even though
offsets farther apart in a full drift sequence may differ more.
If actual centers invert, their swapped positions also belong
to the pair projection. Swapping the realized positions of
nominal centers at gap s adjusts their offsets by opposite
amounts s and reduces or preserves their absolute difference.

Write r = k+1. In a plan robust to k losses, each of the
r residue classes of scheduled indices must itself cover the
map. Its first and last indices can become the surviving
edges after at most k losses. Each of its consecutive pairs
can become consecutive surviving passes by omitting the
r−1 intervening captures. Its minimum count is therefore
the inherited greedy minimum computed at pair drift
D = min(r d, 2e). Summing those lower bounds gives r times
the component count.

For attainment, repeat each center of that component placement
r times. At least one capture survives in every block. The
gap between consecutive surviving indices is at most r, so
cross-block pairs meet the component overlap certificate.
Within-block pairs also overlap under the same bound. In the
admitted cohort every component placement has at least two
centers. The increasing pair limits and the preceding or
following transition prove the overlap at two equal centers,
which the polygon audit also checks directly. Both edges
remain covered. The result archive records the component
centers and their repetition factor.

The [AE-04 producer cards](../../../drone-coordination/docs/results/2026/11-18/tracking-tube-cards.artifact.json)
provide authored absolute radii. The drift and capture losses
are sensitivity assumptions. The result covers geometric
cross-sections. Repeated-line flight dynamics, distinct-view
requirements, navigation calibration, reconstruction and
additional mission energy remain open.
