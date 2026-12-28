# Cross-track coverage when terrain slope changes within the map

At a 10% local slope bound and approximately 2.86° of
independent camera roll, the minimum is still **434 strips
across 36 layout-camera pairs**. However, **18 of the 36**
placements from the plane study fail to preserve 30% overlap
of both guaranteed strip widths. New center coordinates
restore the overlap without adding strips in those cases.
For one retained terrain on corridor 1007, the earlier
multispectral placement gives **28.594% overlap** relative
to one guaranteed width. That percentage comes from the
retained witness and is measured within the model.
[Plane findings](../11-26/terrain-strip-coverage-findings.md)

| Local slope bound | Layout-camera pairs inside the domain | Minimum strips on planes | Minimum strips on varying terrain | Refuted plane placements |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 36 | 339 | 339 | 0 |
| 10% | 36 | 434 | 434 | 18 |
| 18% | 36 | 672 | 672 | 20 |
| 22% | 24 | 312 | 314 | 14 |

The table keeps the registered overlap target and roll
allowance. At 22%, corridor 1007 with RGB needs nine strips
instead of eight. Corridor 1010 with multispectral needs five
instead of four. Twelve other layout-camera pairs remain
outside the model because the terrain can reach the camera
datum inside the map. Both totals at 22% use the same 24
admitted pairs.

For gap-free coverage alone, every minimum and every plane
placement survives the extension. At each map coordinate,
a plane at one of the two extreme slopes already realizes
the highest permissible terrain at that point. The same
pointwise envelope therefore determines gap-free coverage.
Fractional overlap depends on several ray intersections on
the same terrain and can fail even when gap-free coverage
and the strip count agree.

The method bounds the next strip center by a linear program
in three terrain samples plus the datum. Linear interpolation
realizes every feasible knot set. Reflection enforces overlap
relative to the second strip's width. An independent
two-dimensional polygon calculation verifies the exact step
limits. The archive stores the minimum placements, the
one-fewer frontiers and directly projectable terrain witnesses
for failed plane placements.
[Method](../../../../successors/lipschitz-strip-coverage-v1/README.md) ·
[Exact results](../../../../successors/lipschitz-strip-coverage-v1/results/study.json) ·
[Audit](../../../../successors/lipschitz-strip-coverage-v1/results/audit.json)

All 18 layouts and both optical cards are hypothetical.
The study concerns an ideal cross-track row. Along-track
coverage, a terrain survey, camera calibration, image matching
and realized flight performance remain outside this evidence.
[Civil photogrammetry context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf) ·
[Verification](lipschitz-strip-coverage-verification.json)
