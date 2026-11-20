# sensing-aircraft

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Last updated: 2026-11-04

AE-01: an offline sizing laboratory for civilian environmental mapping and
inspection studies. Supply JSON mission/component cards to compare fixed,
sequential and joint finite-grid designs. Results include complete mass ledgers,
energy/reserve accounting, geometric sensing proxies, rejected designs and
mass–energy frontiers. This release uses hypothetical components and uncalibrated
physics. It provides software research evidence, not flight readiness.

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

The [source spec](docs/sources/AE-01-sensing-aircraft.md), frozen protocols in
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
