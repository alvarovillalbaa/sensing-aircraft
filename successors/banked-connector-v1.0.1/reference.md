# Connector equations and interpretation

The [FAA level-turn discussion](https://www.faa.gov/sites/faa.gov/files/regulations_policies/handbooks_manuals/aviation/airplane_handbook/11_afh_ch10.pdf)
(chapter10,p10-2) decomposes lift into vertical and horizontal components and
relates load factor to the bank angle. The [NASA induced-drag relation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/induced-drag-coefficient/)
uses the same wing reference area for CL and Cd. Those sources support the
method. They do not supply measured polars, control limits or a qualified
aircraft. The new rate cap0.3rad/s is explicitly authored.

This work derives its point-mass model from those relationships:

```
L_vertical = m*g; L_radial = m*g*tan(phi)
dpsi/dt = g*tan(phi)/V
dx/dt = V*cos(psi); dy/dt = V*sin(psi)
qS = rho*V**2*S/2
Pbus = (qS*Cd0 + ((m*g)**2+(m*g*tan(phi))**2)/(qS*pi*e*AR))*V/eta + Paux
```

For phi(t)=phi0+q*t, the primary heading increment is
`g/(V*q)*(ln(cos(phi0))-ln(cos(phi(t))))`. The q=0 branch uses constant bank.
The integral of sec(phi)^2 is `(tan(phi_end)-tan(phi_start))/q`, with its
constant-bank limit handled separately. Thus primary bus energy has a closed
phase integral. The independent RK4 route integrates the differential equations
and Cartesian-lift power directly, without calling either primitive.

Each authored turn starts at zero bank, rolls at the rate cap to a bounded peak,
holds if necessary, and rolls back to zero. The integrated heading in both ramps
is `-2*g*ln(cos(phi_peak))/(V*rate_cap)`. For small turn angles, peak bank is
reduced to satisfy this identity instead of allowing negative hold time.

The symmetric R(alpha)-L(pi/2+alpha)-S-L(pi/2+alpha)-R(alpha) connector has total
heading change pi. Its symmetric bank schedule gives psi(T-t)=pi-psi(t), so
the x displacement cancels. Root solving supplies the desired positive y
displacement. Alpha0 plus a middle straight handles wide lane spacing; otherwise
the fixed[0,pi]alpha bracket is bisected. Continuity plus opposite endpoint signs
preserves a root bracket; global monotonicity or shortest-path optimality is not
assumed. A missing bracket is an unresolved family result.

All admitted speeds come from the midpoint of a source-supported interval. Bank
never exceeds atan(V^2/(gR)); thus quasi-steady load, requiredCL and bus power
never exceed their maxima at that bank. Linear bank on each segment makes its
endpoint bank extrema sufficient for these continuous bounds. Zero bank at each
profile boundary provides continuous heading rate/curvature. The slope of bank
can jump: finite roll acceleration, roll torque and actuation energy are absent.

This connector can extend outside the mapping rectangle or cross itself. It
does not establish obstacle/geofence clearance, sensing quality while banked,
terrain clearance, wind correction, dynamic stability or flight authority.
No mapping area is credited during the connector. Its constant payload auxiliary
power is still charged. Length/energy differences from the old piR+spacing proxy
are comparisons between models, not a minimum mission energy or a measured loss.

Only selected factual relationships and citations are retained; no FAA/NASA page
or image is copied and no blanket redistribution license is assigned.
