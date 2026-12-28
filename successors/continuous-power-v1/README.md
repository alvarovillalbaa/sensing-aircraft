# Continuous route power screening v1

Last updated: 2026-11-16

`ae01-continuous-power/1.0.0` corrects per-design power feasibility for the
existing AE-01 mathematical route loads. The original evaluator estimates peak
power only at midpoint energy-integration samples. An even sample count can miss
the maximum of its declared positive half-sine and return a false feasible
power-limit decision. More accurate energy integration does not prove peak-power
feasibility.

The [retained counterexample](results/counterexample.json) uses existing T2 cards
and a declared 232.9274203538221 W limit. At two midpoint samples per turn, the
legacy peak is 230.69097598562007 W; the continuous maximum is
235.16386472202413 W. Legacy status is `feasible`; `screened_result.status` is
`infeasible` with `continuous_power_limit`. This is an authored analytic
counterexample, not a measured aircraft or a newly independent study sample.

For every positive-duration route leg, the frozen model uses
`P(t)=P_drag × penalty × (1+ripple × sin(pi × t/duration)) + auxiliary`.
For nonnegative ripple its maximum is exactly
`P_drag × penalty × (1+ripple) + auxiliary`, attained at half-duration when the
ripple is positive. Turns/loiter carry the model's 1.15 penalty. Mapping,
transit and transfer use 1.0. Continuous and gated sensor loads retain their
actual active/idle auxiliaries, including the sensor-power intervention.
Zero-duration legs contribute no load. The bound is independent of the selected
energy-quadrature interval. Strictly exceeding the declared limit fails; equality
passes this screen only.

Use from the repository root, with no installation:

```sh
PYTHONPATH=src:successors/continuous-power-v1 python3.12 -B -m unittest discover -s successors/continuous-power-v1/tests
PYTHONPATH=src:successors/continuous-power-v1 python3.12 -B successors/continuous-power-v1/diagnose.py --check
```

The public API is `power_envelope.screen(mission, catalog, design, duty=...,
factors=..., step_s=...)`. Use **screened_result**, which preserves the legacy
mass/energy ledger while replacing `power_peak_W` and rejecting any proven
continuous-power violation, including when another legacy condition was unknown.
When the route is outside the original model domain, the screen remains
indeterminate and invents no peak. A passing power screen does not clear other
legacy failures or unknowns. `legacy_result` is retained separately for audit.
Inputs, protocol bytes, successor source and exact legacy source files are
SHA-256 bound in every result; unsupported legacy/protocol bytes fail closed.

This correction does not change numerical energy, mass sizing or historical
outcomes. Peak enters legacy feasibility and hence optimizer filtering, but it
does not drive a mass or energy formula. The unchanged `optimize` function and
its old selections/frontiers have **not** been corrected or reselected; a future
search must screen every candidate before ranking. The complete original
pilot/main results remain reproducible. New code/tests sit outside the frozen
`src` and `tests/unit` discovery paths. The [protocol](protocol.json) records this
post-outcome analytic correction, and the
[verification receipt](../../docs/results/2026/11-16/continuous-power-v1-verification.json)
records the original and successor checks, including the pilot archive boundary.

The modeled route shapes exclude instantaneous climb and sensor-warmup power:
the legacy model assigns those only lumped energy without a duration/shape.
This screen cannot supply their missing transients or establish aircraft power
capability, propeller thrust, flight dynamics, physical operating limits or flight
readiness. Those need separate physical models and evidence. No empirical,
hardware, new-environment, hosted-CI or publication proof is claimed.
