# AE-01 continuous net-moment requirements

Date: 2026-11-18. Version: `ae01/continuous-moment/1.0.0`.

The [new successor](../../../../successors/continuous-moment-v1/README.md)
encloses net rigid-body moment maxima throughout each source phase. Its first
[capture](../../../../successors/continuous-moment-v1/results/study.json)
and [independent audit](../../../../successors/continuous-moment-v1/results/independent.json)
pass. All 1,072 symmetry-reduced jobs and all 456 admitted histories meet the
frozen target: width at most `max(1e-9 N m, 1e-6 * lower bound)` for each of
three absolute components and the moment norm. The 120 source exclusions and
4,032 phase references remain explicit. These are equivalent jobs and reused
histories, not 1,072 independent aircraft or new observations.

The [derivation](../../../../successors/continuous-moment-v1/reference.md)
uses the previously force-aligned `Rz(heading)*Rx(-bank)` prescription. Directed
Decimal60 intervals, exact polynomial hulls and derivative bounds cover every
dyadic leaf; re-evaluated point intervals witness the lower bounds. The separate
Decimal80 implementation reconstructs all 73,352 leaves, checks 293,408
component upper bounds and 8,576 peak-bound endpoints, and compares 12,864
components against a full-Euler point calculation. It shares the written
moment derivation and differentiation rules; it is not a machine-checked formal
proof of the complete implementation.

The earlier 1,024-grid maxima are slightly below the new lower bounds. With
the registered absolute `1e-10 N m` comparison guard:

| Peak | Below continuous lower bound | Overlaps with guard | Largest lower-witness deficit |
| --- | ---: | ---: | ---: |
| Absolute roll Mx | 456 | 0 | 0.0004156915% |
| Absolute pitch My | 353 | 103 | 0.0003755790% |
| Absolute yaw Mz | 421 | 35 | 0.0002625745% |
| Moment norm | 412 | 44 | 0.0003537982% |

The deficit is `(continuous lower witness - old sample) / continuous lower
witness`; the displayed maxima are diagnostics, not physical errors or a claim
of practically large under-sizing. No old sample exceeds the continuous upper
bound beyond the guard. Exact bounds, identifiers and full denominators are in
the [576-case table](continuous-moment-cases.csv), the
[1,072-job table](continuous-moment-jobs.csv) and the
[numerical summary](continuous-moment-numerical-summary.json). All 37,824 CSV
cells were reopened and compared with the raw study objects.

Thirteen authored controls pass on each existing Python 3.11/3.12 runtime,
including an interior peak, held-bank gyroscopic moment and resource-limited
unresolved bounds. Nine [scoped refusals](continuous-moment-refusals.json)
reject incomplete matrices/partitions, narrowed bounds, invalid witnesses and
tested physical/actuator promotions. Two [FND envelopes](continuous-moment-fnd.json)
pass with three tamper denials. Native 19-unit, accounting, main replay and
analysis checks pass; the native 11-envelope linked bundle also passes.
The first native-contract launcher omitted its required source module path;
its [failure](continuous-moment-native-contracts.json) is preserved beside the
[corrected invocation](continuous-moment-native-contracts-followup.json).
Four exact-byte replays pass across Python 3.11 and 3.12, covering both study
and independent audit. Their status and hashes are recorded in the final
[verification receipt](continuous-moment-verification.json).

These enclosures apply to the exact real extension of the executed binary64
coefficients. They do not enclose uncertainty in physical inertia, lift laws or
loads. Required net external moments do not allocate demand among aerodynamic
surfaces, propulsors and servos. Actual control geometry, aerodynamic moment
contributions, actuator effectiveness/power, tracking, stability and independent
aircraft observations remain missing. Parent work and propulsion energy are
unchanged; actuator electrical energy remains null. No mission reranking,
physical capacity qualification or operating authority follows.

Earlier scientific versions, first failures and negatives remain preserved.
No new environment, source export, fresh installation, publication or recovered
laptop merge was performed. Storage Guard failed before large operations; the
overall research goal remains active.
