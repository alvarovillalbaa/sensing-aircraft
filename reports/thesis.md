# AE-01: civilian sensing aircraft sizing with hypothetical components

Last updated: 2026-11-04

This release completes an initial software and synthetic sensitivity study of
mass–energy–coverage trade-offs. Neither hypothesis establishes an improvement
at the chosen meaningful-effect threshold. Joint search does complete two
additional nominal missions where the reference-sensor sequential selection has
no feasible design; this is a separate descriptive result. No measured aircraft,
sensor calibration, real endurance or flight readiness is demonstrated.

## Question and system boundary

Which wing area, aspect ratio, installed pack and payload combinations satisfy
the same civilian spatial mapping mission at minimum takeoff mass? The local
SDK accepts portable mission and component cards. The study uses a conventional
fixed-wing model, hypothetical RGB and higher-power multispectral payloads,
flat-ground geometric quality proxies and an idealized runway origin.
The [model reference](../docs/references/model.md) states every equation and
applicability limit. NASA method references support the equation forms, not the
chosen coefficients. No commercial demand or operational authority is inferred.

## Pilot, freeze and study

The timestamped pilot freeze preceded 12 mission scenarios on three layouts,
with winds 2/7 m/s and 30/60-minute duration constraints. Nineteen invariant tests
were already passing. Joint-minus-sequential mass was zero and gated sensing's
mean energy saving was negative. These findings did not trigger component or
physics tuning. The pilot's original code and decoded outcomes remain archived.
Only bounded storage representation changed to deterministic compression.

The main protocol and scientific source hashes were committed before outcomes.
Eighteen disjoint synthetic layouts, six per square/corridor/patchwork family,
receive winds 0/5/10 m/s and 30/60/90-minute constraints. Their nine variants
remain nested inside each layout. These are 18 synthetic sampling units and
162 mission cases, never 162 independently observed aircraft.

Every case evaluates the same 48-point wing/pack/payload grid. The three methods
share inputs, constraints, objective and a 48-call ceiling. Fixed swaps sensors
on one wing/pack; sequential first selects the wing/pack with the declared RGB
reference sensor, then swaps payloads; joint considers every combination.
Unused baseline budget is reported rather than padded with repeat calls.
The specialist baseline is exhaustive constrained enumeration, globally optimal
only inside this grid. No surrogate, provider, external solver or physical test
was selected. All final runs used zero purchased spend; execution receipts record
elapsed runtime. CPU energy was not measured and no human labeling was performed.

The pilot's H1 variance was degenerate. A naive H2 planning approximation gave
about 76 independent pairs before clustering for a 1% effect. The 18-layout
budget therefore supports a bounded sensitivity study and potentially imprecise
results, not powered confirmation. Whole-world paired bootstrap uses 2,000
seeded draws and 97.5% intervals for two hypotheses. Intervals reflect layout
variation inside these assumptions, not aerodynamic discrepancy or calibration.

## Main results

| Metric | Result and denominator |
|---|---|
| Candidate ledger | 7,776 attempted; 4,086 feasible, 3,668 infeasible, 22 indeterminate |
| Scheduled outcome ledger | 5,184 slots: 1,660 feasible, 2,104 infeasible, 860 indeterminate, 560 unattempted because no nominal design was available |
| Nominal mission completion | Fixed 108/162; sequential 160/162; joint 162/162 |
| Feasible frontier | All 324 per-mission Pareto points retained, alongside every rejected candidate |
| H1 mass difference | Joint minus sequential 0 kg, interval [0, 0], in 160 complete pairs; 2 sequential failures retained separately; **unsupported** |
| H2 energy saving | Continuous minus gated, divided by continuous: −0.5466%; interval [−1.3699%, +0.2724%], all 162 pairs; **imprecise** |
| Duty ablation coverage/completion | Same geometric accepted coverage; continuous and gated both complete 162/162 nominal cases |
| Robust selected designs | Fixed 54/162; sequential 52/162; joint 52/162 feasible across all three declared corners |
| Correlated energy sensitivity | Adverse corner +24.47%, favorable corner −10.47% on attempted selected-design pairs; these are ranges, not probability intervals |

The two extra joint completions are not converted into favorable mass effects
by assigning an arbitrary weight to the missing sequential designs. Missingness
and completion rates remain visible beside conditional effect estimates.
The higher-power payload can widen the swath, but under most selected missions
its mass cost does not justify a lower-mass combination. Gating can save auxiliary
energy during transit/loiter while adding reactivation energy on mapping passes;
its mean benefit does not meet the preregistered +1% threshold.

[Primary analysis](main/analysis.json), [all selected-design outcomes](main/comparison.csv),
[frontier table](main/frontier.csv), [frontier figure](main/frontier.svg), and
[corner sensitivity figure](main/sensitivity.svg) are reproducible artifacts.
[Secondary distributions](main/distributions.json) add mass, energy per accepted
km², end-to-end completion and coverage ranges and clustered intervals. That
descriptive analysis was added after outcomes and makes no new primary claim.
Mass/energy are conditional on feasibility; end-to-end metrics keep all slots.

## Failure cases and numerical credibility

Every selected design is rerun without reselection under correlated battery,
drag, integration mass, efficiency and quality corners; and under out-of-domain
headwind, battery aging, dropout, power spike, overweight integration, exhausted
reserve and unknown quality. Failures stay in the denominator. Exceeding the
wind domain or losing quality information produces an indeterminate decision.
Dropout and exhausted reserve cannot be silently scored as successful flights.
Some overweight or aged cases remain mathematically feasible, which is retained.

Eight-term mass closure and independently accumulated Decimal W·s/3600 accounting
cover all nominal candidates: 1,012,824 intervals, maximum normalized mass
residual 1.69×10⁻¹⁶ and energy residual 1.45×10⁻¹⁵, below the 0.1% gates.
A separate constant-power fixture independently reconstructs the equations.
Deliberate W/Wh, ENU/NED and sensor-frame mismatches are rejected.

All 430 selected designs pass 30/15/7.5-second refinement with stable feasibility.
The maximum energy change is 0.23977%, below 2% and each relevant reserve margin.
Twenty-two coarse candidate decisions remain indeterminate when analytic
quadrature error reaches the reserve decision margin; they were not promoted
to a feasible solution. Numerical precision does not establish physical accuracy.

## Reproduction, rights and limitations

The [acceptance map](../docs/references/acceptance.md) links T1–T5 and R1–R6.
The CLI, SDK, missions, hypothetical component catalog, complete compressed
ledgers, FND-01 envelopes and vehicle/mission cards are local and file-only.
Published payloads retain hashes, units, domains and explicit uncertainty limits.
Eleven envelopes and a linked bundle pass the released FND-01 validator, including
three tamper rejections. This is interchange proof, not aircraft validation.

Second-environment evidence is recorded in the source-export receipt: an isolated,
gitless source copy on already installed Python 3.11, with socket operations
blocked, reproduces main outcomes, original archived pilot, checks, tables,
figures and envelopes exactly from frozen artifacts. Simulation and CLI replay
preserve all discrete outputs exactly and bound floating roundoff by 2×10⁻¹²
normalized error. Python 3.12 changed float summation relative to 3.11; the first
exact-byte replay attempt failed and is preserved. Development used Python 3.12.
This is cross-interpreter numerical replay, not independent implementation or
fresh installation.
The low Storage Guard reserve prevented dependency installs and large builds.
Temporary exports are task-owned and removed after verification.

Inputs are original hypothetical fixtures; no telemetry, personal records or
manufacturer performance values were copied. Unknown physical component
dimensions and calibration remain unknown. Rights are private research use;
public redistribution licensing remains unassigned. Human scientific review was
explicitly deferred by the user and is not claimed complete.

The model omits structural qualification, realistic launch/recovery dynamics,
turn stall/load validation, terrain, optical calibration, weather transients and
real power measurements. It cannot rank actual aircraft or sensor products.
The next scientific increment would acquire permitted component maps and bench
measurements, validate the model domain and freeze a separate external test.
It is outside this single-spec development delivery.
