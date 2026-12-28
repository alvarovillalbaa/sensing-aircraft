# Closed lane connectors with bounded bank rate

The [corrected successor](../../../../successors/banked-connector-v1.0.1/README.md)
retains all 144 source slots. It constructs and independently verifies 114
position/heading connectors; the 30 source-denied slots remain unattempted.
There are no failed or unresolved corrected path calculations. The independent
RK4 audit passed 10,304 checks. Both versions' first reports reproduced exactly
on existing Python 3.12.14 and 3.11.16 runtimes, including the original failed
gate. The [canonical receipt](banked-connector-verification.json) binds the proof.

| Source/path disposition | Count |
|---|---:|
|Source slots|144|
|Source-supported intervals with verified connectors|114|
|Source negatives retained without geometry attempt|30|
|Looping right-left-left-right family|106|
|Two left turns with a middle straight|8|

The control sequence below describes the construction, not its spatial footprint
or obstacle clearance. Each turn starts and ends at zero bank. Zero-angle right
turns disappear in the wide-spacing branch.

```mermaid
flowchart LR
  A["Start: y=0, heading=0, bank=0"] --> B["Right alpha"]
  B --> C["Left pi/2+alpha"]
  C --> D["Optional straight"]
  D --> E["Left pi/2+alpha"]
  E --> F["Right alpha"]
  F --> G["End: y=spacing, heading=pi, bank=0"]
```

Source interval midpoints fix airspeed, and native sensor FOV with the authored
100 m altitude/0.3 overlap fixes spacing. The rate cap is 0.3 rad/s. Bank is
continuous and piecewise linear; curvature/heading rate therefore remain
continuous. Bank acceleration can jump. The construction does not model roll
torque, rolling drag, actuation power or dynamic flight stability.

Primary calculation uses analytic heading and constant-bank displacement, Gauss
quadrature for ramp displacement and an analytic secant-squared energy integral.
Independent RK4 instead integrates position, heading and power derived from
Cartesian lift components at 128 and 256 steps per retained segment. Maximum
independent position closure is 2.439e−9 m; maximum refinement difference is
3.659e−8 m and maximum energy discrepancy is 2.432e−12 Wh. These are numerical
reproduction errors under the model, not physical accuracy or uncertainty.
The [complete summary](banked-connector-v1.0.1-summary.json) retains every pair.

Continuous bounds follow from each segment's linear bank. Endpoint bank extrema
bound load, required lift coefficient and quasi-steady bus power throughout the
segment; roll rate is constant there. Every admitted connector meets the source's
authored load, stall-margin and steady-power conditions. Source cards, the load
cap and bank-rate cap are hypothetical rather than qualified aircraft limits.

The selected constructive paths are 1.077–2.496 times the old piR+spacing length
proxy. Their quasi-steady energy is 1.016–2.399 times a paired static proxy at the
same speed and aircraft parameters. That proxy uses the old 15% propulsion factor
and constant auxiliaries; neither side includes the native artificial 8% ripple,
climb or warmup. A longer constructed family is not proof of the shortest path,
an unavoidable mission-energy penalty or an actual aircraft measurement.

The 30 source-denied slots are not a proof that no connector exists. Their
producer tested sustained turns at the specified radius. Gentler-than-cap bank
profiles or different speeds/radii might allow other connections, but this
artifact contract does not admit or evaluate them. Source negatives are not
silently changed into new feasible trajectories.

The [original v1 capture](../../../../successors/banked-connector-v1/results/study.json)
closed all 114 paths in its own calculation, but its
[independent gate](../../../../successors/banked-connector-v1/results/independent.json)
rejected 32 held-bank-cap checks. Floating residual angles had created tiny hold
segments below the cap in profiles that should be triangular; the largest such
hold was 9.718e−16 s. The [diagnosis](banked-connector-v1-diagnosis.json) retains
all denied cases and 24 distinct authored counterexamples. Version 1.0.1 assigns
exactly zero hold to the triangular regime. Inputs, producer, quadrature,
bisection count, numerical tolerances and independent scientific checker are
byte-identical or unchanged as applicable. Original source/results and its false
gate remain preserved. This is a corrective replay of inspected conditions,
not new independent confirmation.

The original ten authored tests and corrected eleven tests passed in both
runtimes. Native verification passed 19 tests and independently accounted for
1,012,824 historical intervals. Optional FND-01 metadata/raw-payload validation
passed in the existing 3.12 environment with three tamper refusals; it verifies
neither trajectory physics nor operating authority. It was not run in base 3.11.
No dependency or environment was installed.

The native route, original optimizer and mission selections remain historical.
This local still-air connector supplies no ground-wind path, geofence/obstacle
clearance, self-intersection exclusion or sensing credit while banked. Joining
full routes, measured thrust/polars, roll acceleration/torque, climb/warmup and
full mission re-optimization remain open. No physical validation, aircraft
operation, source export, fresh installation or publication is claimed.
