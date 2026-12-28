# Held bank can require roll moment with zero roll acceleration

The [prescribed-attitude successor](../../../../successors/attitude-inertia-v1/README.md)
retains all **456 admitted histories and 120 source exclusions**. It evaluates
the parent's 228 smooth-bank paths under two authored mass-normalized principal
inertia distributions. These are repeated hypothetical inputs, not identified
aircraft inertias, new specimens or an independent holdout.

There are **384 nonzero held-bank phases** across the admitted histories. In
each, bank rate and bank acceleration are zero, yet the required net body roll
moment is nonzero. The term is `(Iz-Iy)*omega_y*omega_z`: heading rotation has
body pitch/yaw components even while bank is held. The scalar shortcut
`Ix*bank_acceleration` misses that resultant moment. All these holds have zero
rotational power in this ideal model; nonzero moment does not require nonzero
instantaneous kinetic-energy change.

Every complete history starts and ends with zero angular velocity. Its endpoint
rotational-energy change is exactly zero in the stored model. The largest
absolute fine-grid signed-work residual is below 2.776e-17 J, while positive
and negative work remain separately nonzero. The positive work and sampled
moment-norm maxima have the following numerical ranges. Extrema round outward
to six decimals; these are presentation bounds on retained numerical values,
not continuous peak bounds or physical uncertainty intervals.

| Bank acceleration cap (rad/s2) | Authored inertia profile | Positive rotational work (J) | Sampled moment-norm maxima (N m) |
| --- | --- | --- | --- |
| 0.15 | compact | [0.034363, 0.125620] | [0.038366, 0.095012] |
| 0.15 | spanwise | [0.062105, 0.181923] | [0.082712, 0.167915] |
| 0.6 | compact | [0.043811, 0.174948] | [0.055642, 0.123365] |
| 0.6 | spanwise | [0.156802, 0.326447] | [0.176098, 0.531854] |

Each row summarizes 114 histories and 96 held-bank phases. The profiles use
exact squared radii `(0.02,0.07,0.08)` and `(0.12,0.03,0.14)` m2 multiplied by
the pinned source mass. Positive principal inertias and triangle inequalities
are checked exactly. Their mathematical admissibility does not establish a
real aircraft distribution, structural allowable or actuator requirement.
The [576-row case CSV](attitude-inertia-cases.csv),
[4,032 phase rows](attitude-inertia-phases.csv) and
[numerical summary](attitude-inertia-numerical-summary.json) retain every result.

## Mechanical work is not electrical consumption

The model prescribes the active orientation `Rz(heading)*Rx(bank)` with zero
pitch. Euler's equations give the resultant external moment of a rigid body
about its center of mass. A separate calculation differentiates angular
momentum in inertial coordinates and transforms it back to body axes. This
checks the reference-frame terms without claiming realistic attitude tracking.

The resultant moment has not been allocated among aerodynamic loads, propeller,
motor, control surface or another mechanism. No hinge motion, rotor momentum,
damping, servo efficiency or energy recovery is identified. Consequently,
**actuator electrical energy stays null**, and the parent's propulsion-energy
ledger is unchanged. Zero signed work, nonzero positive work and sampled moment
requirements are distinct results. None is automatically a bus-energy charge.
The [derivation](../../../../successors/attitude-inertia-v1/reference.md)
records the equations, source context and applicability boundary.

## Verification and preservation

The [first audit](../../../../successors/attitude-inertia-v1/results/independent.json)
passes 489,555 predicates: 371,328 frame-transform comparisons, 32,256 independent
power-quadrature comparisons, 17,040 independent kinetic-energy-variation checks,
28,680 sampled-requirement comparisons, 8,976 endpoint-work checks, 13,008 ledger
predicates, 456 exact-inertia predicates, 13,779 frame predicates and 4,032
instantaneous power-identity predicates. The independent implementation imports
no primary dynamics code. Both routes still share the prescribed physical
model and source assumptions; this is not a formal proof or physical validation.

Twenty-nine artificial controls pass on existing Python 3.12.14 and 3.11.16.
The [phase replays](attitude-inertia-replay.json) record exact portability.
Twelve [structural refusals](attitude-inertia-refusals.json) check the full
576-row source/inertia/evidence admission; expensive dynamics controls are
disabled only for those negatives and remain enabled in the first full audit.
One [FND envelope and three tamper controls](attitude-inertia-fnd.json) pass on
the existing 3.12 validator, without validating the physics.

The [native checks](attitude-inertia-native-checks.json) preserve 19 original
unit tests, independent Decimal accounting of 1,012,824 intervals, exact main
replay, analysis/export checks and the 11-envelope FND bundle. The earlier
pilot launcher/transport refusals and successful original-source replay remain
unchanged; they were not rerun by this increment. The
[canonical receipt](attitude-inertia-verification.json) binds preservation,
exact presentation readback and current workspace inventory.

The next gaps remain identified inertia, aerodynamic/rotor moments, actuator
allocation and power, tracking/stability and physical observations. Sampled
moments do not qualify continuous peaks or hardware capacity. All source
paths/cases are exposed. No mission reranking, flight/control action, physical
qualification or operating authority follows. Storage Guard reported 15.6 GiB
free against 34 GiB required; no installation, environment, current copied
source export, fresh-install proof, publication or recovered-laptop merge was
performed. No temporary source reconstruction was created in this increment.
