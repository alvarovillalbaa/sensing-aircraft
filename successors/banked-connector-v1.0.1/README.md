# Closed bank-rate-limited connector v1.0.1

This is a corrective replay of inspected v1 conditions. The original
[independent denial](../banked-connector-v1/results/independent.json) is preserved:
32 cases had floating-point micro-holds below the bank cap. This version gives
triangular profiles exactly zero hold time. Inputs, source producer, tolerances,
quadrature and independent checker remain unchanged. These reused cases provide
no new independent confirmation. The [diagnosis](../../docs/results/2026/11-17/banked-connector-v1-diagnosis.json)
retains all original failing cases and distinct authored counterexamples.

This AE-01 successor turns a length-only lane-change proxy into a complete
position/heading connector. It includes zero-bank entry/exit, a declared bank-rate
cap, continuous curvature and quasi-steady force/power accounting. It consumes
immutable [sustained-turn source results](../coordinated-turn-v1/results/study.json)
as a versioned artifact; it imports no previous scientific implementation.

The [protocol](protocol.json) registers all144source slots:114admitted intervals
and30source negatives. [Inputs](inputs.json) fix midpoint speed and authored
lane spacing before solving. [Source contract](source-contract.json) binds the
producer, its independent audit and original card sources.

Every turn ramps bank continuously fromzero, holds if needed and returns tozero.
The symmetric R-L-S-L-R family closes opposite headings. A missing root bracket
means only that this registered family did not resolve the connection. It is
never a certificate that every possible path is impossible. Primary quadrature
and independent RK4 use different heading/energy routes.

From this directory, with an existing Python3.11+ runtime:

```
python3 -B -m unittest discover -s tests
python3 -B study.py seal
python3 -B study.py capture --freeze-sha256 HASH
python3 -B study.py replay --freeze-sha256 HASH
python3 -B independent.py --freeze-sha256 HASH --study-sha256 HASH
```

Capture is exclusive; incomplete first attempts cannot restart. Source and
first outputs are never overwritten. Independent checking is read-only and
prints its complete report tostdout. Exact bytes are compared only where the
observed runtimes support them; numerical checks retain their registered units
and tolerances. Small decimal errors do not establish physical accuracy.

This is a constructive still-air point-mass path, not a shortest route or a
complete mission evaluation. Linear bank-rate segments have discontinuous roll
acceleration; roll torque, actuation power, dynamic stability, rolling drag,
obstacles/geofences and measured polars remain unknown. The native mission,
original optimizer and all earlier results remain historical. Nothing operates
an aircraft or confers flight readiness or operating authority.
