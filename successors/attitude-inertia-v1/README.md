# Prescribed attitude inertia and work v1

This AE-01 successor asks what net body moments a rigid body would require to
follow each pinned [smooth-bank connector](../smooth-bank-v1/README.md).
It evaluates two authored diagonal inertia distributions, without identifying
any real airframe, motor, propeller, actuator or material. All prior paths,
source exclusions, first failures and corrected historical replays remain
unchanged and exposed.

The orientation is explicitly `R=Rz(heading)*Rx(bank)`, body to inertial, with
zero pitch. Body angular velocity includes heading rotation as well as bank
rate. Euler's rigid-body equations supply the required *resultant external
moment*. A second calculation differentiates inertial angular momentum.
Neither route assigns the net moment to a control surface or an electric drive.

The [protocol](protocol.json), [derivation](reference.md), inertia assumptions
and source hashes are sealed before first capture. Each source row appears
under both inertia profiles: 456 admitted histories and 120 source-excluded
slots are scheduled. No new measurements, fit, independent holdout or physical
qualification are implied.

Signed rotational work, positive work and negative work are separate ledgers.
Zero endpoint rotational kinetic energy does not imply zero positive work or
zero electrical consumption. Likewise, resultant body-moment power is not
automatically servo shaft power. Electrical actuator energy remains null;
nothing is silently added to the parent's quasi-steady propulsion ledger.

Using an existing Python 3.11+ interpreter from the owner:

```sh
python3 -B -m unittest discover -s successors/attitude-inertia-v1/tests/unit
python3 -B successors/attitude-inertia-v1/study.py seal
python3 -B successors/attitude-inertia-v1/study.py capture --freeze-sha256 FREEZE
python3 -B successors/attitude-inertia-v1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/attitude-inertia-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/attitude-inertia-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

First claims/results are exclusively created; do not overwrite, reseal or
restart an existing phase. Corrections require a successor and retained first
outcomes. Postcapture findings belong in the owner's results directory.
Sampled moment/power maxima are lower estimates of continuous maxima, never
qualified bounds. Aerodynamic moments, roll tracking, flexible structure,
rotor spin momentum, damping and actuator mechanisms are outside this model.
No hardware, control action or operating authority is provided. Storage Guard
continues to govern source exports and installations.
