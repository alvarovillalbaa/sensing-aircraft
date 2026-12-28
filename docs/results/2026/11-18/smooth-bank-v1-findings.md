# Finite bank acceleration increases matched connector costs

The [sealed quintic-bank study](../../../../successors/smooth-bank-v1/README.md)
constructs all 114 source-admitted lane connections under each authored
acceleration cap, 0.15 and 0.6 rad/s2. The other 30 source slots per cap remain
unattempted. Thus 288 rows retain **228 model-supported paths and 60 source
exclusions**, without filtering or a new aircraft/measurement claim.

Every matched new path has greater duration and quasi-steady bus energy than
its pinned piecewise-linear-bank parent. The bounds below round the extrema of
retained numerical differences outward to six decimals. They do not represent
physical uncertainty or a population interval.

| Bank acceleration cap (rad/s2) | Duration increase (s) | Propulsive/auxiliary energy increase (Wh) | Relative energy increase (%) |
| --- | --- | --- | --- |
| 0.15 | [10.799721, 18.544807] | [0.428782, 1.177209] | [36.054523, 158.803255] |
| 0.6 | [5.055607, 11.538989] | [0.204661, 0.706814] | [16.935486, 99.250438] |

These are connector costs at identical aircraft, speed, lane spacing and
quasi-steady polar/efficiency. They are not whole-mission energy penalties.
The 228 paths reuse 48 hypothetical designs and three radii; cap variants are
dependent sensitivities, not independent specimens. The
[288 case rows](smooth-bank-cases.csv), [2,016 phase rows](smooth-bank-segments.csv)
and [full numerical summary](smooth-bank-numerical-summary.json) preserve all
inputs, paths, source exclusions and matched differences.

## What the smoother model adds

Each ramp uses `s(u)=10u^3-15u^4+6u^5`. Bank rate and acceleration vanish at
each end, including joins with holds and straights. Analytic maxima bound rate
and acceleration throughout the ramp. The independent audit checks the stored
binary64 durations with exact rational inequalities; it does not infer peaks
from a time grid. The inherited 0.3 rad/s rate and two acceleration caps are
authored choices, without an identified actuator or measured handling limit.

The symmetric R-L-S-L-R family still starts/ends with zero bank and opposite
headings. Root solving closes lane spacing within the fixed bracket. Numerical
closure does not establish a shortest path, obstacle clearance, acceptable
self-intersection, wind-relative ground track or a complete sensing mission.
The [derivation](../../../../successors/smooth-bank-v1/reference.md) records the
polynomial extrema and the separate geometry/energy trust boundaries.

Quasi-steady bus energy still excludes roll-actuation power, rolling drag,
attitude/lift-tracking dynamics and structural/actuator moments. A finite bank
acceleration supplies a kinematic requirement, not proof that hardware can
execute it. No torque, inertia, actuator efficiency, stability or material
qualification is inferred. No historical mission selection is reranked.

## Checks and retained historical refusals

The [first independent audit](../../../../successors/smooth-bank-v1/results/independent.json)
passes 20,428 predicates: 4,260 exact kinematic, 7,996 frame, 7,032 numerical,
684 RK4 geometry and 456 quasi-steady predicates. RK4 uses an alternative
quintic basis and Cartesian-lift power, without importing the primary model.
Its largest position closure is below 1.019e-8 m; its largest energy
discrepancy from primary quadrature is below 4.556e-12 Wh. Numerical digits
do not establish physical confidence bounds or a formal proof.

Twenty-six artificial controls pass on existing Python 3.12.14 and 3.11.16.
Four [byte-exact phase replays](smooth-bank-replay.json) and twelve
[full-report forgery refusals](smooth-bank-forgeries.json) pass. One
[FND envelope and three tamper controls](smooth-bank-fnd.json) pass using the
existing 3.12 validator; these checks concern structure/integrity.

The [native check](smooth-bank-native-checks.json) passes 19 original unit
tests and independent Decimal accounting of 1,012,824 intervals, then retains
a refusal: the current launcher differs from the historical pilot's source
freeze. The [followup](smooth-bank-native-followup.json) separately passes
main replay, analysis, export-byte comparison and the 11-envelope FND bundle.
It does not relabel that initial refusal as success.

An [original-source pilot attempt](smooth-bank-historical-pilot-replay.json)
then retained a missing-file failure: the historical script expected plain JSON,
while that temporary reconstruction supplied the current gzip transport. A
separate [transport v1.0.1](smooth-bank-historical-pilot-replay-v1.0.1.json)
decodes the unchanged authoritative gzip into its original temporary path.
Every source file matches the original Git revision and freeze. The pilot
replays exactly, decoded original bytes remain unchanged, and the 1,978,334-byte
temporary reconstruction is removed. No historical scientific source/outcome
is corrected or overwritten. Both first refusals remain in the evidence.

The [canonical verification](smooth-bank-verification.json) binds exact
presentation readback, parent/owner preservation, current inventory and these
separately scoped checks. The old connector's original 32 audit denials remain
failed, with its subsequent corrective outcome retained unchanged.

## Remaining applicability limits

All inputs were already exposed. No measurement, fit or independent holdout was
introduced. The next substantive gaps are actuator/inertial roll dynamics,
rolling aerodynamic loads and energy, ground-wind/clearance constraints and
full mission integration, followed by separately identified physical data.
The inherited steady-lift/polar assumptions remain conditional throughout.
No real aircraft, flight permission or operating authority follows.

Storage Guard reported 15.8 GiB free against 34.0 GiB required. No new
dependency/environment was installed. The bounded historical pilot replay is
not a copied export of this successor or fresh-install proof; those remain
unexecuted. No commit, branch, publication, infrastructure action or recovered-
laptop merge was performed. The portfolio goal remains active.
