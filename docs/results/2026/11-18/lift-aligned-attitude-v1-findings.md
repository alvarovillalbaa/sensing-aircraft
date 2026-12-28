# Turn force and prescribed attitude now share an explicit sign convention

The [lift-aligned successor](../../../../successors/lift-aligned-attitude-v1/README.md)
now composes the source turn force with forward-left-up body axes and lift
along +body-z. Under that contract, the active attitude is
`Rz(heading)*Rx(-source_bank)`. The previous positive-bank prescription produces
the opposite horizontal lift component when combined with this new lift-axis
assumption. Its original inverse mechanics remain valid for the arbitrary
prescription it explicitly declared; those calculations are not overwritten.

All **456 admitted histories and 120 source exclusions** remain. The old
composition is incompatible over each of the 4,032 nonzero-bank phases under
the new lift assumption; zero-bank endpoints still agree. The new force
identity holds continuously by the stated rotation/force algebra. At the
registered numerical probes, the largest lift-force residual is below
1.589e-14 N and the largest Newton-balance residual below 1.741e-14 N.
These are arithmetic residuals, not physical force-accuracy claims.

| Source acceleration cap (rad/s2) | Admitted histories | Unique source paths | Largest retained old force discrepancy (N), rounded up | New force residual below (N) |
| --- | --- | --- | --- | --- |
| 0.15 | 228 | 114 | 123.987199 | 1.422e-14 |
| 0.6 | 228 | 114 | 139.975202 | 1.589e-14 |

Each geometry is repeated under the same two authored inertia profiles. These
are not independent physical samples. Old discrepancy values are retained
numerical maxima, rounded upward for presentation. Neither column supplies a
physical uncertainty interval or hardware margin. The
[576 case rows](lift-alignment-cases.csv),
[4,032 phase rows](lift-alignment-phases.csv) and
[numerical summary](lift-alignment-numerical-summary.json) preserve every slot.

## What changes and what is inherited

With `C=diag(-1,-1,1)`, the new body angular velocity, its body-component
derivative and resultant moment equal C times their prior counterparts.
The x/y moment components therefore change sign. Constant diagonal inertia
commutes with C, and C is proper orthogonal. Moment norms, kinetic energy and
instantaneous moment power are invariant. Signed, positive and negative work
are consequently unchanged over the same path.

The report binds **4,488 inherited scalar packets**: 456 history packets and
4,032 phase packets. It transforms endpoint angular velocities and retained
moment witnesses explicitly. Work and sampled norm values remain inherited
from the prior numerical study; they are not new quadrature, new confirmation
or measurements. The 384 held-bank roll moments reverse sign and remain
nonzero. Actuator electrical energy stays null, and source propulsion energy
is unchanged. The [derivation](../../../../successors/lift-aligned-attitude-v1/reference.md)
distinguishes this relation between two prescribed motions from a fixed
relabeling of physical body axes.

## Checks and preservation

The [first audit](../../../../successors/lift-aligned-attitude-v1/results/independent.json)
passes 1,539,171 predicates: 991,872 independent momentum-frame comparisons,
217,728 independent scalar-covariance comparisons, 266,112 independent force
predicates, 16,128 exact vector-map predicates, 4,608 exact parent bindings,
4,488 exact scalar-packet bindings, 4,032 analytic composition predicates,
1,947 frame predicates and 32,256 reported-residual predicates. Full rotation
matrices and inertial angular-momentum derivatives provide the independent
route. The source work audit is bound and reused; it is not rerun here.

Twenty-four artificial controls pass on existing Python 3.12.14 and 3.11.16,
including rational lift composition and proper-rotation covariance identities.
The [phase replays](lift-alignment-replay.json) retain exact portability.
Twelve [structural refusals](lift-alignment-refusals.json) reject altered source,
axis, attitude, vector, scalar-packet and interpretation contracts across the
full case/phase matrix. Independent numerical probes are disabled only for
those negatives and remain present in the complete first audit. One
[FND envelope and three tamper controls](lift-alignment-fnd.json) pass using
the existing 3.12 validator, checking structure/integrity rather than physics.

The [native checks](lift-alignment-native-checks.json) preserve 19 original unit
tests, 1,012,824 independently accounted intervals, exact main replay,
analysis/export comparisons and the 11-envelope FND bundle. Earlier pilot and
CSV-readback failures, their versioned resolutions and every first scientific
outcome remain unchanged. The [canonical receipt](lift-alignment-verification.json)
binds source preservation, presentation readback and the current inventory.

Force/attitude compatibility is a necessary composition condition, not physical
flight validation. The lift-coefficient/angle-of-attack relation, aerodynamic
and rotor moments, real inertia, actuator allocation/power and tracking/stability
remain unresolved. Sampled moment maxima are not continuous capacity bounds.
No mission is reranked and no aircraft or hardware is operated. All cases are
exposed; no holdout or new observation is introduced. Storage Guard reported
12.9 GiB free against 34 GiB required. No new environment, dependency, current
copied source export, fresh-install proof, publication or recovered-laptop
merge was performed. The portfolio goal remains active.
