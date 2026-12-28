# Mapping coverage with drifting offsets and missed captures

At 10% terrain slope, an absolute cross-track error of up to
1 m and drift of up to 0.5 m per scheduled pass, the 36
layout-camera pairs need **441 passes** with all captures,
**900** to tolerate any one missed capture and **1,356** to
tolerate any two. These are sums of the separate minimum
plans. The overlap in both directions and the map edges
must remain covered after any allowed omission.
[Model and proof](../../../../successors/strip-drift-loss-v1/README.md) ·
[Civil mapping context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)

| Adjacent drift limit at ±1 m absolute error | All captures | Any one may be missing | Any two may be missing |
|---:|---:|---:|---:|
| 0 m | 437 | 874 | 1,311 |
| 0.5 m | 441 | 900 | 1,356 |
| 1.0 m | 450 | 906 | 1,359 |
| 2.0 m | 453 | 906 | 1,359 |

With one capture missing, the neighboring surviving passes
can be two scheduled indices apart. With two missing, they
can be three apart. This raises their possible offset
difference, up to 2 m under the absolute bound. Repeating
each center of an exact component layout attains the pass
count. The lower proof separately requires every residue
class of scheduled indices to reach both map edges
and meet the same overlap conditions.
[Exact layouts and thresholds](../../../../successors/strip-drift-loss-v1/results/study.json)

In the tightest of the 33 restorable pairs, preserving the
minimum for zero navigation error at the corresponding loss
budget requires a per-step drift no larger than **78 mm**
without losses, **39 mm** with one and **26 mm** with two.
Each is the largest passing whole-millimetre value on the
registered grid. Three patchwork cases still require more
passes at zero drift because of the absolute error at the
edges. Twelve layout-camera pairs at 22% slope retain their
camera-datum refusal.
[Shared-offset comparison](strip-shared-offset-findings.md) ·
[AE-04 absolute-radius evidence](../../../../../drone-coordination/docs/results/2026/11-18/tracking-tube-cards.artifact.json)

The study allows repeating the same nominal lane and preserves
the indices of missed captures in the drift clock. The
absolute radii, drift and loss budgets are authored. Different
viewpoint requirements, real navigation drift, route energy
and image reconstruction remain open.

The first export stopped at a 28 MiB logical size check.
Raising the logical limit to 36 MiB allowed byte-identical
replay with hardlinks. The independent polygon pass then
reached its 600-second timeout. Verification 1.0.1 reuses
the earlier exact certificates for matching geometries,
checks the new placements with polygon clipping, and applies
the duplicate-overlap proof at every center. Both verification
attempts use the same frozen numerical capture.
[Initial export attempts](../../../../successors/strip-drift-loss-v1/verification-v1.0.1/first-export-attempts.json) ·
[Audit method](../../../../successors/strip-drift-loss-v1/verification-v1.0.1/README.md) ·
[Verification](strip-drift-loss-verification.json)

The audit passed all 6,912 scheduled plan roles and all
108 whole-millimetre thresholds. It reused 1,848 matched
parent placements and evaluated 40,813 independent polygon
limits. The two-owner export copied zero payload bytes.

## Replay from the owner repository

```sh
study=successors/strip-drift-loss-v1
freeze=6408d8f179498bd4ddf661d76f66cc3f2b5111ad4c096f49f4b911ed2510b0d2
capture=e6295dbf2b5b5f98c165ab375f0941ae999fa62c9fa3177e58eb26534c3341a4
audit=e55af8bb1f32a3756d6ccecf52b65a25b9b11b9cd8be49afb11a96ef40f917ef
python3.11 -B "$study/run_drift_loss.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/verification-v1.0.1/run_audit.py" --audit-sha256 "$audit" \
  --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B scripts/check_drift_loss_export.py --freeze-sha256 "$freeze" --study-sha256 "$capture" \
  --audit-sha256 "$audit" --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
