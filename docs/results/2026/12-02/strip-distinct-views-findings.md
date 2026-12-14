# Distinct viewpoints after lost captures

The AE-01 model examines 36 combinations of terrain layout and hypothetical
camera at 100 m above the datum. The local terrain slope is bounded at 10%.
Each pass can drift laterally by up to 1 m from its nominal center. The
lateral offsets of consecutive scheduled passes can differ by up to 0.5 m.
Coverage retains the inherited roll and edge constraints and requires 30%
overlap of each guaranteed strip width. The new constraint sets minimum
actual cross-track separation between consecutive surviving observations.
[First study](../../../../successors/strip-distinct-views-v1/README.md)

With any two captures lost, a 5 m minimum baseline retains all 36
layout-camera pairs and requires 12 additional passes. At 10 m, six
pairs cannot fit three independently edge-covering views. At 20 m,
only ten pairs satisfy all constraints. Each row compares pass totals
on its feasible subset.

| Minimum baseline (m) | Arbitrary losses | Feasible of 36 | Minimum passes | Previous passes on same pairs | Pairs retaining count |
|---:|---:|---:|---:|---:|---:|
| 5 | 0 | 36 | 441 | 441 | 36 |
| 5 | 1 | 36 | 901 | 900 | 35 |
| 5 | 2 | 36 | 1,368 | 1,356 | 28 |
| 10 | 0 | 36 | 441 | 441 | 36 |
| 10 | 1 | 36 | 906 | 900 | 30 |
| 10 | 2 | 30 | 945 | 924 | 16 |
| 20 | 0 | 36 | 441 | 441 | 36 |
| 20 | 1 | 24 | 436 | 426 | 14 |
| 20 | 2 | 10 | 201 | 192 | 5 |

With two losses, any one of the first three scheduled views could be
the first survivor. All three must therefore cover the left map edge.
A 10 m baseline with 0.5 m adjacent drift needs a nominal span of at
least 21 m between the first and third centers. The mirror condition
holds at the right edge. Across the 324 modeled cases, edge spacing
excludes 37 and the overlap constraint across the first possible lost
span excludes a further seven.

The initial 5 cm grid provides 280 feasible witnesses, including eight
whose minimum counts were bounded to two consecutive integers. An
independently checked refinement attains the lower bound in all eight.
Six use exact continuous interval propagation, and two use feasible
centers on a 1 mm grid. All 324 cases have a resolved count or a
continuous exclusion in the resulting model.
[Refinement](../../../../successors/strip-distinct-refine-v1/README.md) ·
[Joined counts](strip-distinct-counts.json)

Both stages reproduced the study bytes in a read-only Gitless export
under Python 3.11 and passed an independent audit under Python 3.12.
The first audit checked 1,296 envelope evaluations and 12,509
surviving-view inequalities. Run the join from the repository root to
check the archived cohort comparison against both verified studies.
[First verification](strip-distinct-views-first-verification.json) ·
[Refinement verification](strip-distinct-refine-verification.json)

```sh
python3.12 -B scripts/join_distinct_views.py docs/results/2026/12-02/strip-distinct-counts.json
```

The geometry assumes an ordered sequence of cross-track centers. It
does not determine along-track image spacing, feature matching,
triangulation accuracy or occlusion over measured terrain. In a
published high-relief field experiment, some single-heading surveys
left reconstruction gaps despite planned overlap. Camera calibration
and a reconstruction comparison on measured data remain open.
[Nesbit and Hugenholtz, field study](https://www.mdpi.com/2072-4292/11/3/239)
