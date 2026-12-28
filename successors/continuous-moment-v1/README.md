# Continuous net-moment envelopes

This successor replaces sampled-only moment requirements with whole-phase
enclosures for the frozen lift-aligned attitude. It retains all 576 slots:
456 admitted histories, 120 source exclusions and 4,032 phase references.
Reflection/time reversal reduce equivalent absolute-peak calculations to
1,072 parameter jobs without changing any path, inertia, signed vector or work.

The [protocol](protocol.json) fixes numerical precision, dyadic refinement,
width targets and resource caps before new certificates. The [derivation](reference.md)
explains the continuous bounds and symmetries. Valid bounds whose width misses
the target remain explicitly unresolved; no source sample is treated as a
continuous upper bound.

These are required **net external moments** under the stated rigid-body model.
The fixed-wing source lacks actuator geometry/effectiveness maps and external
aerodynamic moments, so no control-surface allocation, servo torque, tracking,
electrical actuator energy or physical flight qualification is inferred.
Earlier scalar work and propulsion ledgers remain unchanged.

Run with existing Python 3.11/3.12, standard library only:

```sh
python3.12 -B -m unittest discover -s successors/continuous-moment-v1/tests/unit
python3.12 -B successors/continuous-moment-v1/study.py seal
python3.12 -B successors/continuous-moment-v1/study.py capture --freeze-sha256 FREEZE
python3.12 -B successors/continuous-moment-v1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/continuous-moment-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/continuous-moment-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Claims are exclusive and externally hash-bound. Postfreeze corrections require
a successor retaining first outcomes. No model/control fit, new observations,
independent physical replication, hardware operation or operating authority is
introduced. Source export and fresh installation remain storage-gated.
