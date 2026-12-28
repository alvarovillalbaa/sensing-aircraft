# Terrain slope, roll and minimum civil mapping strip count

For uncertain cross-track slope up to 10% and uncertain camera
roll up to about 2.86°, the minimum number of strips increases
in 35 of the 36 layout-sensor pairs. It stays unchanged in one.
The total rises from 302 to 434 strips, about 44%, when each
pair of adjacent guaranteed strips must overlap by at least
30% of both widths. The largest individual change is 16 to
25 strips for a 1,045 m square layout with the hypothetical RGB
card. All comparisons retain the same 100 m camera datum at
the centre of each map.

| Slope magnitude | Roll magnitude | Coverage target | Covered pairs | Flat reference strips on those pairs | Minimum strips |
|---:|---:|---|---:|---:|---:|
| 0% | 0° | 30% of both guaranteed widths | 36 | 302 | 302 |
| 0% | 2.86° | 30% of both guaranteed widths | 36 | 302 | 339 |
| 10% | 0° | 30% of both guaranteed widths | 36 | 302 | 386 |
| 10% | 2.86° | 30% of both guaranteed widths | 36 | 302 | 434 |
| 10% | 2.86° | Gap-free | 36 | 226 | 315 |
| 18% | 2.86° | 30% of both guaranteed widths | 36 | 302 | 672 |
| 22% | 2.86° | 30% of both guaranteed widths | 24 | 158 | 312 |

At 22%, twelve pairs leave the optical domain because the
terrain can reach the camera datum within the required map.
The other 24 still have admissible cross-sections.
The 22% totals therefore use only the same 24 pairs in both
columns. No case reaches the 128-strip computational ceiling.

## Why the count increases

The cross-section combines a shared slope with independent roll
for each camera strip. The guaranteed strip at each slope
contains exactly the points that remain in the footprint across
all admitted roll angles. A steeper slope raises the highest
terrain toward the camera. The usable lateral widths shrink
near that side, and the placement must serve either slope sign.
Roll uncertainty further moves both guaranteed edges inward.

The ray equation gives a positive denominator across the admitted
domain. Clearing it makes the boundary and overlap constraints
affine in slope. The two extreme slopes then establish the
continuous guarantee. The forward reachable frontier yields
the exact minimum number of strips. An independent backward
calculation checks the minimum and compares the projected edges
at both endpoint slopes and two interior test points.

The layouts, field of view and uncertainty magnitudes are authored.
The overlap target describes a single projected cross-section.
Along-track coverage, point-reconstruction accuracy, calibration,
flight energy and terrain-following behaviour remain outside the
result. [Aerial photogrammetry context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)

[Proof](../../../../successors/terrain-strip-coverage-v1/geometry.md) ·
[Exact results](../../../../successors/terrain-strip-coverage-v1/results/study.json) ·
[Verification](terrain-strip-coverage-verification.json)
