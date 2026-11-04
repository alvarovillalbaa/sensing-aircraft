# AE-01 mathematical model and evidence boundary

Last updated: 2026-11-04

`analytic-v1` is a conventional fixed-wing, steady-level-flight sizing adapter.
Wing area and aspect ratio produce span and chord. Drag uses
`D = rho V² S (Cd0 + CL²/(pi e AR))/2`, with `CL = mg/(rho V² S/2)`.
The [NASA drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/)
and [induced-drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/induced-drag-coefficient/)
support these relationships; they do not calibrate the authored coefficients.
Electrical propulsion demand is `D V / eta`; banked turns and loiter carry a
modeled 15% penalty. A smooth positive half-sine 8% power ripple exercises the
time integrator, with a separate closed-form integral for numerical checking.

Installed mass includes structure (area/span proxy), payload, avionics,
propulsion, installed pack, wiring, thermal provisions and integration margin.
Every input quantity has units and provenance. Geometry keys explicitly carry
SI units. Adapter constants, including the 15% penalty, are declared modeled
assumptions. Nothing is a manufacturer card or measured aircraft result.
Hypothetical RGB and higher-power multispectral classes have optical and
electrical cards; their output supports spatial-quality proxies only.

Available energy is `pack kg × installed Wh/kg × SOC window × aging factor`,
less a separate reserve fraction. Climb `mgh/eta` and sensor warmup are explicit
lumped energy charges. Numerical midpoint integration converts W·s to Wh by
dividing by 3600. Reserve is never added to the SOC window. Installed 185 Wh/kg
is an assumption, not cell-level performance or an EN-02 imported claim.

Mission cards define local ENU, flat-ground AGL, rectangle geometry, deadline,
minimum airborne time, steady +x wind, idealized common runway origin and
reserve. Parallel tracks cover the complete rectangle at declared overlap;
turn path lengths conservatively include a semicircle plus repositioning.
Crosswind crabbing and alternating head/tailwind determine ground speed.
Patchwork adds an idealized closed transfer loop. Loiter fills minimum duration
before recovery. Climb/descent geometry is schematic; takeoff, runway length,
flight dynamics, stall in turns, terrain, loads and certification are unresolved.
The stall-margin test is a screening proxy, never structural/flight assurance.

Swath is `2h tan(FOV/2)`, GSD is swath/pixels. Exposure blur, sampling overlap,
georegistration and dropout gate accepted area. Gated sensing turns the sensor
off outside mapping legs and charges a warmup on every reactivation. It cannot
save energy by silently discarding mapping coverage. Warmup/instant-readiness,
blur and georegistration are unvalidated assumptions; calibration is absent.
Missing quality information produces `indeterminate`. Wind beyond 10 m/s,
airspeed outside 12–25 m/s or altitude outside 30–150 m is indeterminate;
wrong units, frames, provenance or malformed cards are rejected.

All three baselines use the same 48 candidates and a 48-call ceiling. A shared
ledger memoizes identical calculations. Fixed swaps payloads on a fixed wing
and pack. Sequential chooses wing/pack with the first declared reference sensor,
then swaps sensors holding that wing/pack. Joint enumerates all combinations.
Selection minimizes installed mass, then energy, with deterministic tie-breaks.
Enumeration is globally optimal only on this grid. Actual candidates inspected
by each baseline differ as part of its definition; unused budget is not padded
with repeated calls. There is no learned surrogate or external solver.

Refinement uses 30, 15 and 7.5 s maximum intervals. Energy change must be ≤2%
and smaller than the reserve decision margin; otherwise the decision remains
unresolved. The exact analytic integral also gates every evaluated candidate.
Correlated favorable/adverse corners are sensitivity ranges, not probabilities
or calibrated confidence bounds. Robust means feasible at all these corners.

OpenVSP/OpenConcept are optional later fidelity adapters. They are not installed
or claimed executed. This version pins the native adapter and Python environment.
