# Exact refinement of the remaining distinct-view counts

The [first study](../strip-distinct-views-v1/README.md) left
eight count intervals whose endpoints differed by one. For a
zero-loss case, a backwards feasible suffix can be represented
exactly by a closed position interval ([l,u]). A preceding
position (x) admits a successor if (x+b\le u),
(T(x)\ge l), and (T(x)\ge x+b), where (b) is the
minimum nominal spacing and (T) is the overlap upper map.
All three tests are affine inequalities when the support lines
of (T) are used. Forward propagation gives a separate check
of the result. For a missing-capture case the refinement keeps
the initial two-lattice proof and uses progressively finer grids
only at the smaller disputed count.
