# Sustained coordinated-turn constraints

The [source-sealed successor](../../../../successors/coordinated-turn-v1/README.md)
completed all 144 envelopes and 432 point states for the 48 existing hypothetical
designs, at radii of 15, 35 and 70 m. There were no failed calculations or
indeterminate envelope outcomes. The independent force-component calculation
passed 8,525 numerical, structural and continuous-certificate checks. Both first
reports replayed exactly on existing Python 3.12.14 and 3.11.16 runtimes.
The [verification receipt](coordinated-turn-verification.json) binds the evidence.

| Air-relative radius (m) | Designs with a supported speed interval | Model-infeasible designs |
|---:|---:|---:|
|15|18|30|
|35|48|0|
|70|48|0|
|All cases|114|30|

Of the 30 excluded cases at 15 m, 22 cannot satisfy the declared stall margin
at any finite speed. The other eight have disjoint stall, load-factor and
12–25 m/s domain constraints. These negative results are retained. The new
maximum load factor of 2 is an authored mathematical screening condition,
not a qualified structural allowable. The 432 sampled states separately contain
191 model-feasible and 241 model-infeasible points; the continuous certificates
cover intervals rather than inferring them from those samples.

The new physical term follows vertical lift=mg and radial lift=mV²/R. Thus total
lift squared is (mg)²+(mV²/R)². Combining this with the parabolic polar produces
Pbus=aV³+b/V+Paux, where the cubic term includes centripetal induced drag.
The stall-margin inequality becomes delta V⁴≥(mg)². A nonpositive delta proves
that increasing speed cannot recover the declared margin at that radius.
These rearrangements are this project's derivation. The method sources are
the [FAA level-turn force and stall discussion](https://www.faa.gov/sites/faa.gov/files/regulations_policies/handbooks_manuals/aviation/airplane_handbook/11_afh_ch10.pdf),
[NASA induced drag](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/induced-drag-coefficient/)
and [NASA's drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/).
They support the relationships, not the invented aircraft coefficients.

The independent route uses exact rational vertical and horizontal force
components, separate Machin-series bounds for pi, and interval certificates.
Stall and load constraints are monotone in V⁴. Positive a and b make bus power
convex, so its endpoint values bound power throughout a reported interval.
The reported inner interval uses a 1e−40 m/s numerical inset, with independently
checked boundary brackets. Neither this inset, the 1e−50 arithmetic comparison
gate nor the largest numerical discrepancy (9.205e−69 across quantities with
different units) is a physical uncertainty estimate.

There are 78 sampled points that pass the straight-flight lift margin and the
old 15% steady-power proxy but fail the new turn stall margin. This does not
assert that their original whole missions were feasible: their sensing, energy,
mass and route constraints were not re-evaluated by this component study.

Among the 191 supported point states, the fixed 15% proxy underestimates bus
power in 30 cases and overestimates it in 161. One supported contrast at 18 m/s,
35 m radius (`design06`) requires 218.8655 W versus the proxy's 190.3211 W.
A supported 25 m/s, 70 m contrast (`design40`) requires 523.5590 W versus
587.0785 W. These are post-capture descriptive examples, not held-out evidence
or changes to the original optimizer. All contrasts and their explicit statuses
are in [summary v2](coordinated-turn-summary-v2.json).

The [first descriptive summary](coordinated-turn-summary.json) is retained.
Its extrema enumerate all algebraic demands, including rejected states; those
values must not be interpreted as supported operation or post-stall power
predictions. Version 2 restricts performance illustrations to states meeting
every declared lift, load and steady-power condition. The scientific source,
first outcomes and tolerances were not changed after capture.

Native verification passed 19 tests and independently accounted for 1,012,824
historical intervals. The new 13-test authored suite passed on both runtimes,
including impossible radii, disjoint bounds, both power roots, global power
failure, altered evidence/minimum fields and invalid returned-attempt retention.
The earlier 12-test development receipt remains intact. The separate FND-01
envelope passed in the existing 3.12 environment with three tamper refusals;
this checks metadata/payload integrity, not aerodynamics. Its optional check
was not executed in the base 3.11 runtime. No dependency was installed.

The native SDK, its continuous-power successor, mission outcomes and selections
remain historical. Native turn legs combine arc length and repositioning without
closed curvature or rolling transitions, so this envelope cannot silently
replace their entire force history. Route closure, entry/exit dynamics,
wind-relative ground trajectories, climb/warmup/ripple transients, thrust and
propeller availability, measured polars, qualified load/stall limits and complete
mission re-optimization remain open. This is no empirical validation, flight
readiness or operating authority. Source export and fresh installation remain
unverified; no Git publication or recovered-laptop integration occurred.
