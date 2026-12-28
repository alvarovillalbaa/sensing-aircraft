# Shared navigation bias in civilian mapping strips

At 10% local slope and a 1 m position-error radius per pass, the
minimum across all 36 map-camera pairs is **453 strips with
independent offsets, 450 with a half-shared radius and 437 with
fully shared bias**. Without position error the total is **434**.
The common part cancels in the distance between realized centers.
Each realized center still has to stay inside the map and both map
boundaries still have to be covered. Terrain and camera roll keep
their inherited allowances.

| Local slope bound | Admitted pairs | Zero error | Independent 1 m | Shared 0.5 m + individual 0.5 m | Shared 1 m |
|---:|---:|---:|---:|---:|---:|
| 0% | 36 | 339 | 346 | 343 | 340 |
| 10% | 36 | 434 | 453 | 450 | 437 |
| 18% | 36 | 672 | 737 | 704 | 682 |
| 22% | 24 | 314 | 337 | 324 | 316 |

The 22% comparison retains twelve camera-datum exclusions under
every error decomposition. The totals use the same pairs within
each row. All admitted pairs have finite certified placements at
every registered radius and split. At 10% and 1 m, fully shared
bias recovers 16 of the 19 strips added by the independent error
model. Fifteen of the 18 affected pairs recover their error-free
count. All three residual cases are patchwork layouts and retain
one extra strip each.

On flat terrain, a fully shared offset leaves the overlap
constraint unchanged. The extra strip in the flat-terrain total
comes from the boundary margins alone. The multispectral camera
on corridor layout 1010 needs four strips with shared 1 m bias and
three with zero error.

The hardest case that recovers its count at 10% slope is the RGB
camera on square layout 1003. A shared component of 961 mm and
39 mm of individual error preserves its 25 strips. With 960 mm
shared and 40 mm individual, every 25-strip placement fails.
Patchwork layout 1017 with RGB still needs 15 strips under wholly
shared 1 m bias, versus 14 without error.

The new proof minimizes the overlap allowance over the **entire**
common-bias interval on every transition. It uses both required
width-relative overlap conditions and exact greedy minimality.
The audit recomputes limiting terrain profiles through polygon
clipping at each possible bias breakpoint and confirms the
integer-millimetre restoration decisions.
[Model and proof](../../../../successors/strip-shared-offset-v1/README.md)

The inherited position radii are authored sensitivity inputs from
AE-04. The fraction shared across strips is a scenario parameter.
Real navigation-error structure, terrain, and image reconstruction
remain open. [Position-radius evidence](../11-28/strip-center-error-findings.md) ·
[Civil mapping context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)

- [Protocol](../../../../successors/strip-shared-offset-v1/protocol.json) and [exact layouts and thresholds](../../../../successors/strip-shared-offset-v1/results/study.json)
- [Independent audit and two-owner source export](strip-shared-offset-verification.json)

To repeat the export from the owner repository:

```sh
python3.12 -B scripts/check_shared_offset_export.py \
  --freeze-sha256 7076be1323ad5f2cfd8841ea5eb6f3e008fa656abb0b76dc83f628f0b4e5c289 \
  --study-sha256 cc1012b129d02c0bc8528b5e3f02078ba3a486ee3b79831b22f87fe2ae5c2fe0 \
  --replay-python python3.11
```
