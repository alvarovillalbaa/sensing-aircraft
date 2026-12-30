# Working in sensing-aircraft

Last updated: 2026-11-04

Implement AE-01 only. Read README.md, docs/provenance/AE-01-sensing-aircraft.md,
docs/references/model.md and the selected experiments/*protocol.json first.
Keep the SDK offline and standard-library only. Preserve freezes and original
outcomes; behavior changes after a freeze require a new protocol/version.
All component cards are hypothetical T2 fixtures, never aircraft performance.

Run `PYTHONPATH=src python3.12 -m unittest discover -s tests/unit`,
`PYTHONPATH=src python3.12 scripts/verify.py` and `git diff --check`.
No dependency installs, large builds or environments while Storage Guard fails.
No physical operation, flight control, providers or other portfolio spec work.

Use the [frozen replay procedure](docs/runbooks/frozen-replay.md) before running a study that checks historical paths or file hashes. Preserve the original bindings and outcomes.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
