# Quintic bank transitions and the point-mass energy boundary

The [FAA level-turn discussion](https://www.faa.gov/sites/faa.gov/files/regulations_policies/handbooks_manuals/aviation/airplane_handbook/11_afh_ch10.pdf)
(chapter 10, printed page 10-2) describes vertical and horizontal lift in level
turns. [NASA's induced-drag relation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/induced-drag-coefficient/)
uses the same wing area for lift and drag coefficients. Both were read for
method context, not aircraft-specific data. No page, image or operational
instruction is copied. The inherited hypothetical cards remain uncalibrated.

## Finite acceleration by construction

For a ramp from bank `a` to `b`, duration `D`, and `u=t/D`, define

```
s(u) = 10u^3 - 15u^4 + 6u^5
phi(t) = a + (b-a)*s(u)
s'(u) = 30u^2*(1-u)^2
s''(u) = 60u*(1-u)*(1-2u)
```

The function increases from zero to one. Both derivatives vanish at the
endpoints. Maximum `s'` is `15/8`; maximum absolute `s''` is `10*sqrt(3)/3`,
at `(3 +/- sqrt(3))/6`. Choosing
`D >= max(15*abs(b-a)/(8*rate_cap), sqrt(10*sqrt(3)*abs(b-a)/(3*acceleration_cap)))`
therefore bounds both derivatives throughout the ramp. A fixed 1e-12 relative
upward guard protects the binary64 duration construction. The audit checks
these inequalities using exact rational interpretations of the stored floats:

```
15*abs(b-a)/8 <= rate_cap*D
(100/3)*(b-a)^2 <= acceleration_cap^2 * D^4
```

This removes any need to trust a sampled peak or a rounded square root in the
kinematic admission check. The polynomial derivation remains trusted; unit
fixtures verify its coefficient/endpoint identities. It is not a formal proof
checker or a qualified control/structural limit. Jerk, moments, inertia and
actuation energy are not identified.

## Turn shape and closure

As in the source, speed is constant and `psi'=g*tan(phi)/V`. A positive turn
ramps from zero to peak bank, optionally holds, and returns to zero. The two
ramps have equal heading integrals. Their total heading increases continuously
with peak bank because ramp duration and the integrand both increase. If the
requested angle is smaller than the cap-bank ramp contribution, 52 bisections
choose a lower peak and hold is exactly zero. Otherwise the cap bank is held
for the remaining angle. No sub-cap micro-hold is inferred from roundoff.

The same symmetric R(alpha)-L(pi/2+alpha)-S-L(pi/2+alpha)-R(alpha) schedule
has total heading pi and `psi(T-t)=pi-psi(t)`. Thus its x displacement cancels;
twice the first-half y displacement plus the middle straight supplies lane
spacing. The alpha bracket is [0,pi], with 52 sign-preserving bisections when
needed. A numerical missing bracket is only a failure to construct this family.
No global monotonicity or optimality assumption is required.

The primary integrates heading and planar position with composite 8-point
Gauss quadrature, four panels, then reevaluates the same schedule at eight
panels. Constant-bank position uses circular/straight primitives. The audit
independently integrates the differential equations at 128 and 256 substeps
per segment, evaluating the quintic in a different polynomial basis. Numerical
agreement and refinement are retained with predeclared tolerances; this is not
a rigorous floating-point enclosure of the path or a physical confidence bound.

## Continuous bounds and energy

Monotone ramps put maximum absolute bank at their endpoints. Load, CL and
quasi-steady bus power increase with absolute bank under the fixed source polar:

```
vertical_lift = m*g; radial_lift = m*g*tan(phi)
qS = rho*V^2*S/2
Pbus = [qS*Cd0 + ((m*g)^2 + radial_lift^2)/(qS*pi*e*AR)]*V/eta + Paux
```

The primary integrates the equivalent constant-plus-sec(phi)^2 form. RK4
integrates the Cartesian-lift expression directly. Each new path is compared
with its pinned parent at exactly matched aircraft, speed and lane spacing.
These are model-to-model duration, length and propulsive-energy differences,
not measured aircraft costs. Slow bank ramps can change the loop geometry;
no sign of an energy difference is presumed.

The source bank cap is inherited from `atan(V^2/(gR))`, so the source inner
speed interval supplies the same quasi-steady force/power boundary. No claim
is made for inertial attitude tracking, aerodynamic rolling moments, actuator
sizing, dynamic stability, wind-relative ground paths or complete mission
service. All two-cap variants share exposed hypothetical designs; they cannot
be interpreted as independent specimens or empirical validation.
