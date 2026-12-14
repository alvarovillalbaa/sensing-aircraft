# Cross-track placement error changes the minimum strip count

At a **10% local slope bound** and the inherited roll allowance,
the minimum for 30% overlap rises from **434 to 453 strips** across
36 layout-camera pairs when each strip center can move by up to
**1 m**. Eighteen pairs need more strips. At **0.05 m**, only the
RGB card on patchwork layout 1017 changes, from 14 to 15.
[AE-04 position cards](../../../../../drone-coordination/successors/tracking-tube-v1/cards.json) ·
[Exact positions](../../../../successors/strip-center-error-v1/results/study.json)

| Local slope bound | Admitted pairs | Zero error | 0.05 m | 0.25 m | 1 m |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 36 | 339 | 339 | 340 | 346 |
| 10% | 36 | 434 | 435 | 439 | 453 |
| 18% | 36 | 672 | 675 | 689 | 737 |
| 22% | 24 | 314 | 314 | 319 | 337 |

The twelve inherited camera-datum refusals stay explicit at 22%.
All other layout-camera pairs retain finite placements within the
128-strip search limit at every imported radius.

At 10%, the tightest case is patchwork layout 1017 with RGB.
Its original 14 strips can be placed at **19 mm** of center error,
and every 14-strip placement fails at **20 mm** under the registered
map and uncertainty rules. Eighteen pairs retain their original
count through the full 1 m grid endpoint. These are allowances
for individually bounded offsets to planned strip centers.

The [AE-04 evidence envelope](../../../../../drone-coordination/docs/results/2026/11-18/tracking-tube-cards.artifact.json)
binds the authored position radii. The consumer projects a
Euclidean ball to an interval along the cross-track axis. It keeps
both placements inside the inherited map domain, checks overlap
at the two extreme actual centers and admits every terrain in
the original Lipschitz class. The independent audit verifies
the saturated transitions and the next-grid exclusions.
[Registered method](../../../../successors/strip-center-error-v1/README.md) ·
[Independent audit](../../../../successors/strip-center-error-v1/results/audit.json) ·
[Verification](strip-center-error-verification.json)

The four radii are modeled assumptions. Real tracking accuracy,
field geometry, energy and image reconstruction remain open.
[Civil photogrammetry context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)
