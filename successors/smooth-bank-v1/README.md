# Acceleration-limited smooth bank connectors v1

This additive AE-01 study replaces the previous piecewise-linear bank ramps
with quintic ramps. Bank, bank rate and bank acceleration are continuous at
every phase boundary. Two authored acceleration caps, 0.15 and 0.6 rad/s2,
share the parent's 0.3 rad/s rate cap, aircraft inputs, midpoint speeds and
lane spacings. The [parent](../banked-connector-v1.0.1/README.md), its first
version's failed audit and all source exclusions remain unchanged.

All 144 exposed source cases appear under both caps. The 30 source exclusions
per cap remain unattempted; they are not universal no-path certificates.
Supported paths are constructive members of the same symmetric R-L-S-L-R
family, with zero-bank endpoints. A missing numerical bracket remains a family
failure. Neither root solving nor smoothing establishes a shortest path.

The [derivation](reference.md) separates analytic kinematic bounds, quadrature
and independent RK4 equation checks. [Protocol](protocol.json) and
[source contract](source-contract.json) are sealed before first capture.
All cases are reused computational inputs, without a new observation, fit,
independent holdout or physical aircraft qualification.

Using an existing Python 3.11+ interpreter from the repository:

```sh
python3 -B -m unittest discover -s successors/smooth-bank-v1/tests/unit
python3 -B successors/smooth-bank-v1/study.py seal
python3 -B successors/smooth-bank-v1/study.py capture --freeze-sha256 FREEZE
python3 -B successors/smooth-bank-v1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/smooth-bank-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/smooth-bank-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

First claims and outputs use exclusive creation. Do not reseal, rewrite or
restart an existing phase; any correction requires a successor with retained
first outcomes. Current findings and verification belong in the owner's
results directory, outside this immutable scientific stage.

Quasi-steady bus energy excludes roll actuation, rolling drag, dynamic lift
tracking, torque and control-system power. Finite kinematic acceleration does
not identify an actuator or prove dynamic stability. Wind, obstacles, geofences,
self-intersection, mapping quality, full missions and flight authority remain
outside scope. Storage Guard also governs copied source export and fresh
installation; historical receipts do not prove either for this successor.
