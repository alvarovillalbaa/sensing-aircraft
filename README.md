# sensing-aircraft

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

Last updated: 2026-12-03

AE-01: an offline sizing laboratory for civilian environmental mapping and
inspection studies. Supply JSON mission/component cards to compare fixed,
sequential and joint finite-grid designs. Results include complete mass ledgers,
energy/reserve accounting, geometric sensing proxies, rejected designs and
mass–energy frontiers. This release uses hypothetical components and uncalibrated
physics. It provides software research evidence, not flight readiness.

Use the [portable strip replay](tools/portable-strip-replay/README.md) to
replay the frozen terrain and shared-coverage studies on another host.

For the registered edge and neighboring-view checks, a burst
of up to a given length and the same number of arbitrary
misses have identical feasible geometries. At a 5 m minimum
baseline, all 36 pairs handle three losses and 30 handle four.
A 20 m baseline fails the edge-spacing condition in both cases.
[Findings](docs/results/2026/12-03/strip-burst-loss-findings.md) ·
[Verification](docs/results/2026/12-03/strip-burst-loss-verification.json)

With two missed captures, a 5 m minimum baseline keeps all 36
layout-camera pairs feasible and raises the pass total from 1,356
to 1,368. At 10 m, six pairs fail the edge-spacing condition.
The remaining 30 require 945 passes against 924 on the same pairs.
[Findings](docs/results/2026/12-02/strip-distinct-views-findings.md) ·
[Joined counts](docs/results/2026/12-02/strip-distinct-counts.json)

At 10% terrain slope, ±1 m absolute offset and 0.5 m drift
between scheduled passes, 36 layout-camera pairs need 441
passes with no losses, 900 for any one missed capture and
1,356 for any two. Repeating component lanes attains the
minimum under the declared overlap and edge constraints.
[Study](successors/strip-drift-loss-v1/README.md) ·
[Findings](docs/results/2026/12-02/strip-drift-loss-findings.md) ·
[Verification](docs/results/2026/12-02/strip-drift-loss-verification.json)

At 10% local slope, sharing the full 1 m cross-track offset
reduces the minimum from 453 to 437 strips. The error-free
count is 434. Fifteen of 18 affected layout-camera pairs
recover their original count. The other three need one
additional strip each.
[Findings](docs/results/2026/12-02/strip-shared-offset-findings.md) ·
[Verification](docs/results/2026/12-02/strip-shared-offset-verification.json)

At 10% local slope, importing the AE-04 position radii raises the
minimum from 434 strips with zero center error to 453 at 1 m.
The tightest case keeps its original count at 19 mm and loses it
at 20 mm. Eighteen of 36 pairs keep their count through 1 m.
[Study](successors/strip-center-error-v1/README.md) ·
[Findings](docs/results/2026/11-28/strip-center-error-findings.md) ·
[Verification](docs/results/2026/11-28/strip-center-error-verification.json)

With a 10% bound on local terrain slope, the same 434 strips
cover all 36 layout-camera pairs after adjusting the centers.
Eighteen plane placements fail the 30% overlap requirement
on admissible profiles. At 22% local slope, the 24 admitted
pairs need 314 strips compared with 312 on planes.
[Study](successors/lipschitz-strip-coverage-v1/README.md) ·
[Findings](docs/results/2026/11-27/lipschitz-strip-coverage-findings.md) ·
[Verification](docs/results/2026/11-27/lipschitz-strip-coverage-verification.json)

The [terrain coverage study](successors/terrain-strip-coverage-v1/README.md)
raises the minimum from 302 to 434 strips across 36 layout-sensor
pairs with cross-track slope up to 10% and camera roll up to
2.86°. It requires 30% overlap of both guaranteed strip widths.
At a 22% slope bound, twelve pairs fail the camera-datum condition.
[Findings](docs/results/2026/11-26/terrain-strip-coverage-findings.md) ·
[Verification](docs/results/2026/11-26/terrain-strip-coverage-verification.json)

The additive [continuous-power correction screen](successors/continuous-power-v1/README.md)
checks exact route-load maxima independently of energy-quadrature sampling.
Use its `screened_result` for corrected per-design power feasibility; the
original SDK, optimizer selections and frozen outcomes below remain historical.

The separate [coordinated-turn successor](successors/coordinated-turn-v1/README.md)
now derives lift, induced drag, turn stall and a continuous speed envelope for
the existing 48 hypothetical designs. Its [144-case findings](docs/results/2026/11-17/coordinated-turn-v1-findings.md)
retain 114 supported intervals and 30 model-infeasible cases. This component
boundary does not replace the native route geometry or re-rank full missions;
the authored load cap and aerodynamic cards remain unqualified.

A [closed connector successor](successors/banked-connector-v1.0.1/README.md)
now adds zero-bank entry/exit, bounded bank rate and explicit position/heading
closure. Its [corrective study](docs/results/2026/11-17/banked-connector-v1.0.1-findings.md)
verifies 114 paths while retaining 30 source-denied slots. The initial version's
32 independent denials remain preserved; version 1.0.1 removes numerical
micro-holds with unchanged cases and tolerances. These constructive still-air
paths do not establish a shortest route or complete mission/flight feasibility.

The [smooth-bank successor](successors/smooth-bank-v1/README.md) now also
bounds bank acceleration with quintic ramps and continuous rate/acceleration
at phase boundaries. Its [findings](docs/results/2026/11-18/smooth-bank-v1-findings.md)
retain 114 paths and 30 source exclusions under each of two authored caps.
Every matched connector takes longer and uses more quasi-steady bus energy;
relative increases are about 36–159% at 0.15 rad/s2 and 17–100% at 0.6 rad/s2.
Those are connector-only model differences. Roll torque/actuation energy,
dynamic stability and physical flight feasibility remain unestablished.

The [prescribed-attitude inertia study](successors/attitude-inertia-v1/README.md)
now computes conditional net rigid-body moments and separate signed/positive/
negative rotational work for those paths. Its [findings](docs/results/2026/11-18/attitude-inertia-v1-findings.md)
retain 456 histories and 120 source exclusions under two authored inertia
profiles. In 384 held-bank phases, a gyroscopic roll moment persists despite
zero bank rate/acceleration. Signed work closes to zero while positive work
remains nonzero. Electrical actuator energy stays null and prior propulsion
energy is unchanged; actual inertia, aerodynamic moments and actuator power
remain unidentified.

The [lift-aligned attitude contract](successors/lift-aligned-attitude-v1/README.md)
now makes body axes and lift direction explicit. Its
[findings](docs/results/2026/11-18/lift-aligned-attitude-v1-findings.md) show that
the old arbitrary attitude cannot compose with +body-z lift at nonzero bank.
The new negative-bank active rotation closes the source turn-force identity;
x/y moment signs change while scalar work and norms are inherited unchanged.
All 456 histories and 120 exclusions remain. This resolves a model-composition
condition without identifying a real aircraft, actuator or aerodynamic law.

The [continuous-moment successor](successors/continuous-moment-v1/README.md)
now encloses whole-phase net moment peaks instead of relying on sampled maxima.
Its [findings](docs/results/2026/11-18/continuous-moment-v1-findings.md) retain
456 histories and 120 exclusions. All 1,072 equivalent phase jobs meet the
frozen width target; an independent interval reconstruction checks every leaf.
Legacy case maxima are slightly below the continuous lower bounds in all
456 roll comparisons (largest displayed deficit about 0.000416%). These are
conditional net moment requirements, with actual control geometry, aerodynamic
contributions, actuator allocation and electrical energy still unidentified.

Python 3.11+; runtime dependencies: none. No installation is needed:

```sh
PYTHONPATH=src python3.12 -m sensing_aircraft optimize examples/optimize.json
PYTHONPATH=src python3.12 -m sensing_aircraft evaluate examples/evaluate.json
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
PYTHONPATH=src python3.12 scripts/verify.py
PYTHONPATH=src python3.12 scripts/study.py replay main
PYTHONPATH=src python3.12 scripts/analyze.py main --check
PYTHONPATH=src python3.12 scripts/check_source_export.py --python /opt/homebrew/bin/python3.11
git diff --check
```

Input objects contain `mission`, `catalog`, and for evaluation `design`.
Optional evaluation keys: `duty` (`continuous`/`gated`), `factors`, `step_s`,
`trace`. Output statuses are `feasible`, `infeasible`, `indeterminate`; malformed
input exits 2 with an error. Mathematical feasibility is always conditional.
The [model reference](docs/references/model.md) describes all equations,
parameter units, unsupported regimes and baseline definitions. Custom catalogs
must retain version 1's required units/provenance fields; the grid is capped at
1000 designs. CLI never calls a service or controls equipment.

The [source spec](docs/provenance/AE-01-sensing-aircraft.md), frozen protocols in
`experiments/`, full ledgers in `results/`, [thesis](reports/thesis.md) and
[acceptance map](docs/references/acceptance.md) own scope and evidence. Source
records identify method references separately from invented physical values.
FND-01 evidence envelopes are checked with the separately released validator;
the SDK and bundled examples run without another repository or network.

No new dependency environment was installed: Storage Guard was below its 30 GiB
reserve. Second-environment proof means a gitless source export on another
already installed Python interpreter; it is not fresh-install or independent
physical validation. Human scientific review is deferred by the user's explicit
instruction. No data/code redistribution license is assigned in this private
research delivery. No inference of flight permission or product qualification.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
