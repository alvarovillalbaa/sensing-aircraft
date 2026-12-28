# Cross-track strip coverage under contiguous capture losses

A single burst of up to a given number of lost captures
requires the same edge and neighboring-pair checks as the
same number of arbitrary losses. Every possible first or last
survivor can be exposed by deleting a prefix or suffix. Every
possible adjacent surviving pair can be exposed by deleting
only the captures between it. Those deletions form a contiguous
burst, and missed captures still occupy their original positions
in the drift clock. The two loss models therefore admit exactly
the same strip geometries under these local checks.
[Method](../../../../successors/strip-burst-loss-v1/README.md)

The extension covers the same 36 layout-camera pairs at a 10%
slope bound, 1 m absolute cross-track error and 0.5 m per-pass
drift. It preserves the 30% overlap in both directions and
the registered actual separation between surviving viewpoints.

| Minimum baseline | Maximum losses | Feasible pairs of 36 | Minimum scheduled passes on those pairs | Passes for two losses on the same pairs |
|---:|---:|---:|---:|---:|
| 5 m | 3 | 36 | 1,846 | 1,368 |
| 5 m | 4 | 30 | 1,583 | 934 |
| 10 m | 3 | 23 | 820 | 609 |
| 10 m | 4 | 10 | 335 | 198 |
| 20 m | 3 | 0 | — | — |
| 20 m | 4 | 0 | — | — |

Across the 216 new cases, 99 exact minima are attained and
the other 117 fail the necessary edge spacing. With three
lost captures, four candidate first survivors must each cover
the left edge. At a 20 m actual baseline their nominal centers
must span at least 61.5 m. No registered combination has that
much protected space at the edge. For four losses the necessary
span rises to 82 m. The 1 mm grid closes the three counts
that the initial grid left unresolved or bracketed.
[Exact count and exclusion results](../../../../successors/strip-burst-loss-v1/results/study.json) ·
[Two-loss comparator](../12-02/strip-distinct-counts.json)

The audit enumerates 15,352 single-burst and no-loss tapes
across the 99 witnesses. It checks the exact terrain envelopes
and verifies the rejected counts independently. Python 3.11
reproduced the captured bytes and Python 3.12 passed the
independent audit in an isolated two-owner stage. Physical
positioning drift, along-track imagery and reconstruction
accuracy remain unverified. Field work has measured differences
in reconstruction gaps and accuracy across image configurations
in high-relief terrain.
[Verification](strip-burst-loss-verification.json) ·
[Nesbit and Hugenholtz, field study](https://www.mdpi.com/2072-4292/11/3/239)
