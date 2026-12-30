# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/sensing-aircraft" && cd "$work/sensing-aircraft"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/sensing-aircraft/tree/a9dc689d2f0dd668317a4caa32f427aacc290620) with tree `cf7cabdfce2faa6b463490711cc08eab00c247bd`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [docs/sources/AE-01-sensing-aircraft.md](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/docs/sources/AE-01-sensing-aircraft.md) | [docs/provenance/AE-01-sensing-aircraft.md](../../docs/provenance/AE-01-sensing-aircraft.md) |
