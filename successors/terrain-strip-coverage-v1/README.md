# Robust cross-track coverage on sloping terrain

Use the 18 authored civil mapping layouts and both sensor cards.
The map is a cross-track interval, and the terrain is a plane
passing through its centre. The camera height relative to that
datum is fixed. A shared uncertain slope applies to the whole map.
Each strip has an independently bounded camera roll.

The guaranteed strip at a specified slope is the intersection of
the footprints for all admissible roll angles. Compare complete
cross-track coverage alone and coverage with a minimum overlap
relative to both guaranteed strips. The optical geometry uses a
single idealised camera row. Along-track coverage, image quality,
lens distortion and motion are separate work.

The registered derivation reduces every gap and overlap constraint
to an affine condition in slope after clearing positive denominators.
Two slope endpoints therefore suffice. A forward greedy construction
gives the minimum strip count under the declared geometry. An
independent backward construction checks each count and lower bound.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Derivation](geometry.md) ·
[Findings](../../docs/results/2026/11-26/terrain-strip-coverage-findings.md) ·
[Verification](../../docs/results/2026/11-26/terrain-strip-coverage-verification.json)
