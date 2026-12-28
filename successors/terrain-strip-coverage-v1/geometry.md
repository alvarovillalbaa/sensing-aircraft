# Projection and minimum strip count

Let `H` be the fixed camera height above the datum, `x` the
camera's cross-track coordinate and `s` the terrain slope.
Terrain elevation at cross-track coordinate `X` is `sX`.
A camera ray with signed tangent `u` projects to
`X = (x + H u)/(1 + s u)`. Under positive clearance and
positive denominators, the projected endpoint increases with
`u`. With half-field tangent `T` and an independent roll
tangent bounded in magnitude by `R`, the worst inward edges
have tangents `±k`, where `k = (T − R)/(1 + T R)`.

The guaranteed strip at a fixed slope is therefore the interval
from `L(x) = (x − H k)/(1 − s k)` to
`U(x) = (x + H k)/(1 + s k)`. These endpoints increase
with the camera coordinate. The model requires coverage of
`[−W/2,W/2]`, with every camera coordinate inside that span.
At `|s| ≤ S` this requires the first coordinate to be at most
`B = H k − (W/2)(1 + S k)` and the last to be at least `−B`.
A nonnegative `B` admits a single centred camera.

For adjacent coordinates `x ≤ y`, require `U(x) − L(y)`
to be at least fraction `q` of each guaranteed strip's
width. Clearing the positive denominator `1 − (s k)^2`
yields two conditions.

```text
(1 + s k) y          ≤ 2 H k (1 − q) + (1 − s k + 2 q s k) x
(1 + (1 − 2q) s k) y ≤ 2 H k (1 − q) + (1 − s k) x
```

Both hold on the entire slope interval when they hold at both
endpoints, because their residuals are affine in slope. Each
gives an increasing affine upper bound on `y` as a function
of `x`. The minimum of these upper bounds is increasing,
so starting at `B` and taking the largest permitted next
coordinate is optimal by induction. The last coordinate can
be clipped at `−B`. A previous reachable frontier below
`−B` proves one fewer strip is impossible under the declared
constraints. Strict clearance and positive `k` give positive
permitted steps until that target is reached.

The audit reconstructs the same inequalities from independently
projected intervals at the slope endpoints. It works backwards
from `−B`, solving for the smallest previous coordinate, and
verifies that the minimum number of transitions reaches `B`.
Exact values are rational extensions of the original recorded
width and compiled half-field tangents.
