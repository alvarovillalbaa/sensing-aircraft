# Cross-track strip overlap with bounded center error

Keep the [varying-terrain geometry](../lipschitz-strip-coverage-v1/README.md)
and import four authored position radii from the
[AE-04 tracking cards](../../../drone-coordination/successors/tracking-tube-v1/cards.json).
Their Euclidean bounds project to the same radii in any one
cross-track direction. Each planned center may realize any offset
in its interval. Terrain, roll and camera inputs follow the
registered parent geometry.

Let F be the increasing next-center allowance for overlap relative
to the left guaranteed strip. Reflection gives the condition for
overlap relative to the right strip. For planned centers x ≤ y and
offset bound e, both requirements hold if and only if they hold at
actual centers x−e and y+e. Both extreme offsets are admissible.
Any other actual pair, even if its order reverses, has its smaller
center at or to the right of x−e and its larger center at or to the
left of y+e. Both overlap inequalities become weaker in that direction.

At the map edges, shift the first and last placement thresholds
toward their respective map boundaries by e. Admit only planned
centers whose entire offset interval stays inside the map. The
farthest allowed next nominal center follows by evaluating the
parent's allowance at x−e and subtracting e from the actual
successor cap. The resulting reach is monotone in x, so choosing
the farthest center minimizes the number of strips.

At 10% local slope, keep the original minimum number of strips
and find each layout's largest allowed error on the 1 mm grid.
The witness at that point and the one-millimetre-larger exclusion
bound the threshold. A passing endpoint at 1 m gives a lower bound
on the threshold. The audit uses direct polygon inequalities and
every step of the optimal placement certificate.

The AE-04 card values are synthetic sensitivity radii.
Measured tracking accuracy, reconstruction quality, real terrain
and field performance remain open.
[Civil photogrammetry context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_center_error.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_center_error.py --freeze-sha256 <pin> --study-sha256 <pin>
```
