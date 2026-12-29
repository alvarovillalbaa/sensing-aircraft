# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/sensing-aircraft/tree/a9dc689d2f0dd668317a4caa32f427aacc290620) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the following file byte-identical at its registered path. [This study record](../../successors/continuous-moment-v1/source-contract.json) pins [docs/sources/AE-01-sensing-aircraft.md](../../docs/sources/AE-01-sensing-aircraft.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [docs/sources/AE-01-sensing-aircraft.md](../../docs/sources/AE-01-sensing-aircraft.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/sensing-aircraft/archive/a9dc689d2f0dd668317a4caa32f427aacc290620.tar.gz).

~~~sh
set -eo pipefail
revision=a9dc689d2f0dd668317a4caa32f427aacc290620
test "$(git rev-parse "$revision^{tree}")" = "cf7cabdfce2faa6b463490711cc08eab00c247bd"
stage=$(mktemp -d)
git archive --format=tar --prefix=sensing-aircraft/ "$revision" | tar -xf - -C "$stage"
cd "$stage/sensing-aircraft"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 360 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/AE-01-sensing-aircraft.md](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/docs/sources/AE-01-sensing-aircraft.md) | [docs/sources/AE-01-sensing-aircraft.md](../../docs/sources/AE-01-sensing-aircraft.md) | 3feae1dc2521ec350d18c6154763881edd442b7a8c6510a5ef441fb6f9cb6693 |
| [docs/sources/provenance.json](https://github.com/alvarovillalbaa/sensing-aircraft/blob/a9dc689d2f0dd668317a4caa32f427aacc290620/docs/sources/provenance.json) | [docs/provenance/provenance.json](../../docs/provenance/provenance.json) | 49345f2136d225b1af6cf837df670132cb18b4bd79bb53f3d5d41287fa02ef42 |
