# Cross-track overlap with changing terrain slope

The [plane study](../terrain-strip-coverage-v1/README.md) uses
one slope across a map. Here the 18 layouts and two cameras
face every elevation function with `z(0)=0` and a bounded
cross-track slope in the Lipschitz sense. Roll may vary
independently between strips. A single terrain is shared.

Write `k` for the inherited inward tangent, `C=kH` and
`w(X)=k z(X)`. Then `w` has Lipschitz constant `g=kS`.
The guaranteed left and right edges of a strip at `x` solve
`L−w(L)=x−C` and `U+w(U)=x+C`. Both left sides are
strictly increasing. Strict clearance at camera centers
places `L<x<U`. Under the parent optical-domain condition,
larger ray tangents give larger projected endpoints.

Let `q` be the minimum overlap as a fraction of both widths.
For the first strip's width, the left edge of the next strip
must be at or left of `M=qL+(1−q)U`. At a fixed terrain the
upper bound on the next center is `M+C−w(M)`. Its minimum
over terrain functions is `F(x)`. For fixed `x`, the unknowns
are `L,U,w(M)`. The terrain values at `L,U` come from the two
ray equations. Split the order of the four knots at the datum.
Adjacent Lipschitz inequalities on each ordered set are
necessary and sufficient because linear interpolation with
constant extrapolation realizes every feasible set of knots.
Each resulting minimization is a bounded linear program with
an affine dependence on `x`.

For any one terrain, advancing `x) increases both ray edges
by at least the advance divided by `1+g`. It increases the
next-center bound by at least `(1−g)/(1+g)` times the advance.
Taking the infimum preserves that lower growth bound.
Reflection gives the second strip's overlap condition
`−x ≤ F(−y)` for its center `y`. The first requires
`y ≤ F(x)`. Both give an increasing bound on `y`, so the
greedy farthest-center construction is optimal. The first
and last centers come from the pointwise highest terrain
`S|X|` at the map boundaries.

The independent audit eliminates the overlap-point elevation.
Its highest possible value is the minimum of three upper
cones from the datum and the two ray intersections. Clipping
a two-dimensional polygon by the active cone gives the
exact bound through a different calculation. Each internal
step saturates at least one audited constraint. A feasible
step clipped to the right boundary carries the final strip.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_lipschitz.py replay --freeze-sha256 <pin>
python3.12 -B audit_lipschitz.py --freeze-sha256 <pin> --study-sha256 <pin>
```

This cross-section model treats overlap as a geometric share
of guaranteed strip width. Field reconstruction and sensor
calibration remain open.
[Civil photogrammetry context](https://www.blm.gov/sites/default/files/documents/files/Library_BLMTechnicalNote428_0.pdf)
