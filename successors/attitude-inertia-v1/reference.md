# Rigid-body inverse dynamics and the mechanical port boundary

[MIT Dynamics L28, page 3](https://ocw.mit.edu/courses/16-07-dynamics-fall-2009/5e1d8699338146e5127080b880b906d6_MIT16_07F09_Lec28.pdf)
gives angular-momentum balance in body axes and its principal-axis form.
[L27, page 3](https://ocw.mit.edu/courses/16-07-dynamics-fall-2009/3f7bef60a5ca8288a61a5b1d5a9b6fe7_MIT16_07F09_Lec27.pdf)
separates translational and rotational kinetic energy. These were read as
mathematical references; they supply none of this study's aircraft parameters.
No source figures or explanatory passages are reproduced.

## Orientation, units and inverse moment

Use right-handed body axes and active `R=Rz(psi)*Rx(phi)` from body to inertial.
Phi is the source bank angle; psi is the source path heading; pitch is zero.
This specifies an attitude convention, without asserting aerodynamic alignment
or realistic attitude tracking. Absolute heading is immaterial to body moments
and kinetic energy, but heading rate is essential. Let `p=phi'`, `a=phi''`,
`w=psi'=g*tan(phi)/V` and `b=psi''=(g/V)*sec(phi)^2*p`. Directly differentiating R
gives body components

```
omega = (p, w*sin(phi), w*cos(phi))
omega_dot_body = (a, b*sin(phi)+w*p*cos(phi),
                    b*cos(phi)-w*p*sin(phi))
M = I*omega_dot_body + omega cross (I*omega)
K = (omega dot I*omega)/2
P = M dot omega = K'
```

The inertia tensor is constant and diagonal about the center of mass. The
two exact authored squared-radius profiles (m2) multiply the pinned source
mass: compact `(0.02,0.07,0.08)` and spanwise `(0.12,0.03,0.14)`.
All principal moments are positive and satisfy the three triangle inequalities.
These distributions are mathematically realizable sensitivities, not inferred
aircraft inertia or uncertainty intervals. No rotating internal components,
changing mass, off-diagonal products, flexibility or aerodynamic moments are
identified. Moment is in N m, angular rate in rad/s, work in J.

In principal components, the gyroscopic roll contribution is
`(Iz-Iy)*omega_y*omega_z`. During a held nonzero bank, p=a=b=0,
but that term can remain nonzero. A shortcut using only `Ix*a` then misses a
required resultant roll moment. Gyroscopic moment has zero dot product with
omega and therefore contributes no net rotational power. A nonzero moment
with zero power is not contradictory and does not imply zero actuator losses.

## Independent frame calculation

The audit does not import the primary dynamics implementation. It forms Rx,
the cross-product generators X and Z, and at an instant with psi=0 computes

```
R = Rx(phi)
Rdot = w*Z*R + p*X*R
Rddot = b*Z*R + w^2*Z^2*R + 2*w*p*Z*X*R + a*X*R + p^2*X^2*R
skew(omega) = R^T*Rdot
skew(omega_dot_body) = Rdot^T*Rdot + R^T*Rddot
Hdot_inertial = Rdot*(I*omega) + R*(I*omega_dot_body)
M_body = R^T*Hdot_inertial
```

Setting instantaneous absolute heading to zero is an inertial-axis rotation,
not deletion of heading rate. An alternate polynomial basis evaluates bank,
rate and acceleration at nine fixed points in every phase. The transformed
moment, angular rates and kinetic energy are compared with the primary route.
Both still trust the prescribed orientation, inertia assumptions and installed
floating arithmetic; this is not a formal checker or an independent experiment.

## Work and numerical scope

Composite Simpson integration at 512 and 1024 subintervals integrates P,
max(P,0) and max(-P,0). Their values and refinement differences stay separate.
The audit independently sums positive/negative increments of sampled K on
1024 and 2048 partitions. This variation estimate approaches the same positive
and negative work without using the primary torque or power functions.
Nonsmooth positive-part quadrature has its own fixed tolerance. No formal
extremum count or rigorous continuous work enclosure is claimed.

Each full connector begins/ends at zero bank and zero bank rate, hence w=0
and K=0. Its signed rotational work is therefore zero in this ideal model,
while positive and negative work generally remain nonzero. Per-phase signed
work is checked against its endpoint K difference. Exact rational identities
also check gyroscopic zero power and principal-axis inertia admission on
authored controls.

The maximum moment or power seen on a finite grid is only a sampled maximum.
It cannot prove an actuator capacity margin or a continuous peak bound.
No damping, energy-recovery efficiency, control allocation, control-surface
hinge work, electrical draw or servo mechanism is specified. Resultant
external-moment work may involve aerodynamic energy exchange; it is not a
separate electrical charge to add to the old propulsion energy. The report
therefore leaves actuator electrical energy null, with no full-mission update,
flight qualification, stability conclusion or operating authority.
