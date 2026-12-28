# Shared navigation bias and independent cross-track error

The [independent-offset study](../strip-center-error-v1/README.md)
lets each nominal strip center move separately by up to the
imported radius e. Here every realized center is x+t+ε, with one
shared t bounded by b and a separate ε bounded by j=e−b. Each
center's absolute error is still bounded by e. All center
intervals stay inside the map and both map-edge constraints
retain the same e allowance.

Let F(u) be the inherited continuous increasing next-center
limit for overlap relative to the left strip. At fixed t, the
worst extremes for two nominal centers x ≤ y are x+t−j and
y+t+j. The forward robust bound is
`G(x) = x − 2j + min(F(u)−u)`, where u ranges from x−j−b
through x−j+b. Reflection gives the second overlap constraint
`−x ≤ G(−y)`. Neither overlap inequality relies on independent
choices of t for the pair. Both constraints must hold for every t.

On each validity interval in the inherited parametric terrain
program, F is the lower envelope of affine candidates. Minimize
each candidate less u over its intersection with the sliding
interval. Its own endpoint minimizer moves affinely until it
touches the candidate's validity endpoint. These pieces form
an exact lower envelope for G. G is strictly increasing because
it is an infimum of translated copies of F with a common
positive lower growth bound. Its reflected inverse gives the
second increasing next-center constraint. Choosing the first
center as far inward as coverage permits and each next center
as far right as overlap permits minimizes the number of strips.

Increasing b while keeping e fixed nests the error sets. A shared
offset for larger b can be clipped to the smaller interval and
its excess absorbed within the increased individual allowance.
This justifies integer-millimetre bisection of the second result.

The audit minimizes the shifted gap using independent terrain
polygons. Between source validity endpoints, F minus u is a
concave lower envelope, so its minimum over a clipped interval
occurs at an endpoint. The audit checks both directed inequalities
and saturation at those exact points.

These are geometric cross-sections with authored uncertainty.
Joint navigation statistics, image reconstruction, real terrain
and energy remain open.
