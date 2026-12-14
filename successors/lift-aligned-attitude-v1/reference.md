# Explicit lift direction and covariance of prescribed attitude

The [FAA level-turn discussion, printed page 10-2](https://www.faa.gov/sites/faa.gov/files/regulations_policies/handbooks_manuals/aviation/airplane_handbook/11_afh_ch10.pdf)
describes vertical lift maintaining altitude and horizontal lift turning the
aircraft. That method context was read; it supplies no measured parameter here.
The following coordinate composition and covariance are derived for this
workspace's stated equations. The prior
[rigid-body derivation](../attitude-inertia-v1/reference.md) owns its different
orientation and work calculation, which remain unchanged.

## Forward-left-up and the source force

In inertial ENU, heading psi has tangent `(cos(psi),sin(psi),0)` and left normal
`n=(-sin(psi),cos(psi),0)`. Use a right-handed body frame x forward, y left,
z up, equal to the inertial axes at zero heading/bank. This is an explicit
contract, not an unstated aerospace forward-right-down convention. Let beta
be the source bank parameter, with `psi'=g*tan(beta)/V`.

The source level-turn lift force is
`F_required = m*g*(-sin(psi)*tan(beta),cos(psi)*tan(beta),1)`.
With magnitude `L=m*g/cos(beta)` along +body-z, the old active attitude
`R_plus=Rz(psi)*Rx(beta)` produces the opposite horizontal component. Its
force discrepancy is
`2*m*g*tan(beta)*(sin(psi),-cos(psi),0)`, of norm
`2*m*g*abs(tan(beta))`. It vanishes at zero bank only. This is an incompatibility
of the composition with +body-z lift, not an error in the old inverse moments
for its explicitly arbitrary prescribed attitude.

The new `R_minus=Rz(psi)*Rx(-beta)` gives
`R_minus*e_z=(-sin(psi)*sin(beta),cos(psi)*sin(beta),cos(beta))`.
Multiplication by L yields exactly the required force. Adding gravity leaves
`m*V*psi'*n`, so the point-mass translational balance also closes. The
identity holds continuously over the source ramps and both turn directions;
finite point checks are additional numerical controls, not its proof basis.

This force convention does not close a lift-coefficient/angle-of-attack law,
aerodynamic moments, control allocation or flexible aircraft dynamics. Pitch
is prescribed zero. No actual wing or body alignment is identified by the
hypothetical component cards.

## Vector signs and invariant scalars

Let `p=beta'`, `a=beta''`, `w=psi'` and `b=psi''`. The old angular velocity is
`omega_plus=(p,w*sin(beta),w*cos(beta))`. In the new attitude,
`omega_minus=(-p,-w*sin(beta),w*cos(beta)) = C*omega_plus`, where
`C=diag(-1,-1,1)`. The body-component derivatives obey the same relation.
Since C is a proper orthogonal matrix and the fixed diagonal inertia commutes
with C, `M_minus=C*M_plus` for Euler's resultant moments. Thus the x/y moment
components change sign, while moment norms, kinetic energy and instantaneous
moment power are invariant. This is a relation between two different
prescribed motions, not a claim that their physical orientations differ by
one fixed body-frame relabeling.

All continuous signed/positive/negative work is therefore unchanged, as are
quadrature values on the same nodes. Published work/norm values are inherited
with exact parent-phase hashes and explicit provenance; they are not recomputed
work or new confirmation. The moment witnesses and endpoint angular velocities
are transformed componentwise. The conditional held-bank roll moment reverses
sign but remains nonzero. The electrical actuator port stays unidentified.

## Independent checks

The primary computes source/old/new force directly and corrected Euler
moments with the signed bank mapping. The independent route forms full
`Rz(psi)*Rx(phi)` matrices for force and differentiates inertial angular
momentum for moments. At phi=-beta, roll rate and acceleration are negative
source derivatives, while heading rate/acceleration retain their source signs.
Nine fixed normalized nodes per phase and three fixed headings are checked.
The source's existing scalar-work audit is bound and reused, not rerun here.

T2 controls use exact rational sine/cosine parameterizations to check lift
composition, proper-rotation cross-product covariance and diagonal-inertia
invariance without floating trigonometry. The analytic derivation, installed
arithmetic, source physics and inertia assumptions remain trusted. Numerical
residuals are not physical uncertainty intervals or hardware margins.
