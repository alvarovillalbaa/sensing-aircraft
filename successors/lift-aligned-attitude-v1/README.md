# Lift-aligned prescribed attitude v1

This additive AE-01 successor composes the source turn force with an explicit
body-axis/lift convention. It keeps body x forward, y left, z up, inertial ENU,
and lift along +body-z. Positive source bank beta gives positive heading rate
`g*tan(beta)/V`. The compatible active attitude is
`R=Rz(heading)*Rx(-beta)`, rather than the
[prior arbitrary prescription](../attitude-inertia-v1/README.md).

The old prescription was explicitly not aerodynamically aligned. Its rigid-body
calculations remain valid for that prescription. Composing it with the new
+body-z lift convention would reverse the horizontal turn force. This study
retains that incompatibility and supplies a versioned composition contract;
it never rewrites the earlier sources, first outcomes or work ledgers.

All 576 prior inertia slots remain, with 456 admitted histories and 120 source
exclusions. Corrected vector components are explicitly mapped and independently
checked against the new attitude. Scalar work, kinetic energy and moment norms
are inherited by a proven component covariance, not presented as newly
integrated or independent evidence. Actuator electrical energy remains null.

The [derivation](reference.md), [protocol](protocol.json) and
[source contract](source-contract.json) are sealed before first capture.
Numerical force checks and rotation-matrix momentum derivatives supplement
the analytic identities. They are neither formal proofs nor physical data.

From the owner, using existing Python 3.11+:

```sh
python3 -B -m unittest discover -s successors/lift-aligned-attitude-v1/tests/unit
python3 -B successors/lift-aligned-attitude-v1/study.py seal
python3 -B successors/lift-aligned-attitude-v1/study.py capture --freeze-sha256 FREEZE
python3 -B successors/lift-aligned-attitude-v1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/lift-aligned-attitude-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/lift-aligned-attitude-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Claims/results are exclusive. Postseal corrections require another successor,
retaining first failures. No trajectory, speed, aircraft card, inertia or work
is refitted. Force alignment alone does not establish an angle-of-attack law,
aerodynamic moment, actuator allocation, tracking/stability or aircraft
execution. Sampled moment maxima remain sampled quantities. No physical flight,
hardware operation or operating authority follows. Source export and fresh
installation remain subject to Storage Guard.
