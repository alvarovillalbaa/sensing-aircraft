# AE-01 requirement evidence

Last updated: 2026-11-04

The delivery is the initial local simulation research package in the ZIP. Human
scientific review is deferred by the user's explicit instruction. No physical
flight, empirical accuracy, fresh-installation or hosted-CI claim is made.

| Requirement | Implementation and authoritative evidence |
|---|---|
| T1 mission/quality/rights/freeze | Source spec; component_cards/catalog.json; missions/*.json.gz; pilot/main protocols and timestamped hash freezes; separate whole-layout and weather IDs; source provenance |
| T2 ledgers/analytic baseline | model.py; 19 T2 tests; complete candidate ledger in results/main/study.json.gz including all rejects; independent constant-power identity and full Decimal energy reconstruction |
| T3 geometry/sensing adapter | Native parametric conventional-wing-v1; route continuity, ENU/AGL checks, ground-track wind, GSD/blur/sampling/georegistration proxies; no OpenVSP execution claim |
| T4 matched search/robustness | Three baselines; 48-candidate common ceiling; main 18 layouts × 3 wind × 3 duration = 162 cases, 7776 candidate rows and 5184 scheduled outcome slots; 3 corners and 7 fault cases per arm; duty ablation holds selected geometry/pack/sensor fixed |
| T5 thesis/reusable artifact | README reproduction commands; reports/thesis.md; comparison/frontier tables and SVGs; secondary distributions; exported vehicle/mission cards and 11 FND-01 envelopes with linked bundle |
| R1 mass closure/units/provenance | All candidate mass ledgers have 8 terms; physical card quantities carry unit/evidence/source; geometry fields use explicit SI suffixes; independent normalized mass residual ≤0.001; unknown dimensions/physical calibration not inferred |
| R2 energy/units/frames | Independently calculated constant-power fixture; independent Decimal reconstruction of every nominal candidate interval; W/Wh and ENU/NED/sensor-frame mismatch rejection tests |
| R3 refinement | 430 selected designs × 30/15/7.5 s; all resolved, maximum relative change 0.23977%, below 2% and smaller than each reserve decision margin. Twenty-two candidate decisions remain indeterminate when coarse error reaches the margin |
| R4 three families/all denominators/uncertainty | Square/corridor/patchwork, 6 synthetic layouts each; complete candidates, selected nominal and corner/fault outcomes; paired whole-world bootstrap; all feasible Pareto points and rejected reasons retained; distributions cover mass, energy per accepted km², completion and coverage |
| R5 hypotheses | reports/main/analysis.json: H1 unsupported for mass (0 kg in 160 complete pairs; 2 missing sequential); H2 imprecise, −0.5466% energy saving, 97.5% interval [−1.3699%, +0.2724%]. Completion denominators reported separately |
| R6 second environment | docs/results/2026/11-04/source-export.json: gitless export to a task-owned temporary folder; Python 3.11 versus development 3.12, socket operations blocked; original pilot/main numerical replay (all non-float outputs exact, float error ≤2e-12), independent accounting, byte-identical tables/figures/envelopes and numerical CLI equality; temporary export removed |

Detailed original outputs and freezes remain immutable. Pilot code/output are
archived in results/pilot/source.tar.gz; compression changed storage only.
The current scientific freeze covers SDK, tests, runner, primary analysis,
accounting verifier, protocol and inputs. Export/publication utilities have
separate source-export proof. Secondary distributions are explicitly post hoc.

Optional EN-02, AE-03, AE-06 and FND-02 integrations were not selected. These
cards have no authority outside their listed synthetic mission/model domains.
Bench power, wind-tunnel calibration, aircraft measurements and responsible
operational qualification belong to a separately scoped extension.
