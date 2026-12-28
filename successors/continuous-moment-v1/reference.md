# Required moments between source samples

The [lift-aligned source](../lift-aligned-attitude-v1/reference.md) prescribes
`R=Rz(heading)*Rx(-beta)` in forward-left-up principal axes, with
`heading_rate=(g/V)*tan(beta)`. The source's finite samples do not bound a
continuous moment maximum. No component efficacy map is available to allocate
the net resultant among aerodynamic surfaces, propulsors or servos.

## Closed moment functional

Let k=g/V, s=sin(beta), c=cos(beta), v=beta_dot, a=beta_ddot, and constant
principal inertias Ix,Iy,Iz. Euler's equation gives

```
Mx = -Ix*a - (Iz-Iy)*k^2*s^3/c
My = -k*v*s*(Ix+Iy-Iz+Iy/c^2)
Mz =  k*v*(Iz*c+(Iy-Ix)*s^2/c).
```

The independent point control constructs omega/alpha and omega cross I*omega
directly rather than assuming these cancellations. A held bank retains Mx's
gyroscopic term. The exact numerical extension uses the executed binary64
phase endpoints,duration,speed,gravity and inertias, not physically uncertain
coefficients or literal floating-point evaluation as a continuous function.
Source point comparisons retain a separate fixed numeric guard.

Bank transitions use `h(u)=10u^3-15u^4+6u^5` with u in[0,1]. h is monotone;
h' has its maximum at1/2. Exact rational Bernstein coefficients enclose h''
and h''' on each dyadic cell. All admitted source banks lie within the declared
|beta|<=1.25rad, where sine is monotone, cosine positive and cosine extrema
follow endpoint magnitudes or its value1 at zero.

## Interval proof and refinement

The primary encloses endpoint sine/cosine with alternating degree49/48 Taylor
polynomials plus the next absolute term; the terms decrease on this domain.
Directed Decimal60 elementary operations include rounding. The
[official Decimal specification documentation](https://docs.python.org/3.12/library/decimal.html)
explains explicit contexts and exact conversion of binary64 input. Default
28-digit arithmetic is not used for certificate operations.

Dual interval arithmetic propagates derivatives with respect to u. Intersect
the natural expression range on a cell with its mean-value form

```
M(u) in M(mid) + M'(cell)*(u-mid).
```

Apply the same construction to squared moment norm before square rooting.
Every resulting cell upper bound covers the whole cell. Re-evaluated point
intervals witness lower bounds on each peak; fixed guide nodes and inherited
norm-witness locations merely choose those points. No floating sample becomes
an upper bound or a lower proof without directed re-evaluation.

Adaptively split the cell with greatest normalized remaining gap, with fixed
ties, depth and leaf budget. Store the final complete dyadic partition and
four point-witness coordinates. The independent checker reconstructs every
leaf at Decimal80, using degree65/64 power/factorial Taylor evaluation, cubic
Bezier endpoint/derivative controls and the exact quadratic jerk range. It
checks global upper containment, witness lower bounds and continuous coverage.
It also cross-checks full Euler point moments at a separately fixed guard.

The primary root bounds use exact integer-square-root arithmetic on a1e-60
grid. The reference brackets a library root and confirms the squared endpoints
with exact rationals. The shared written derivation, derivative rules and
source coefficient policy remain trusted; this is no machine-checked formal
proof of the entire implementation and no empirical uncertainty interval.

## Symmetry and scientific boundary

Under beta -> -beta, (Mx,My,Mz) -> (-Mx,My,-Mz). Under phase time reversal,
beta_dot changes sign and beta_ddot does not, giving (Mx,My,Mz) -> (Mx,-My,-Mz)
at the reversed time. Thus all component absolute peaks and moment-norm peaks
are invariant under the four combined transformations. Canonicalization saves
duplicate computation, not new independent evidence. Signed source vectors,
rotational work and source exclusions are retained through explicit row hashes.

Case bounds take maxima across the source phases. Their widths and any guarded
legacy-sample discrepancies remain numerical diagnostics. An ideal independent
net-moment box would have to cover these component requirements, but actual
actuator demands cannot be assigned without aerodynamic moment contributions,
control geometry,mechanism loads and identified efficacy maps. No electrical
actuator energy, mission reranking, inertia identification, wind/stability,
flexibility or flight authority follows from a narrow numerical enclosure.
