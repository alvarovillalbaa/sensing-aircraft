# Loss-tolerant strip coverage with distinct views

The [drift/loss study](../strip-drift-loss-v1/README.md) attained its
coverage minima by repeating centers. This successor adds a
horizontal baseline between consecutive surviving observations. It
keeps the original terrain and roll model, edge tests, overlapping
widths and bounded lateral drift. The baseline is a declared fraction
of height above the datum.

With absolute positional radius (e), drift (d), and views (t)
scheduled indices apart, the uncertainty in their separation is at
most (min(td,2e)). Requiring adjacent nominal centers to be
separated by (b=B+d) guarantees the minimum actual baseline (B)
at every surviving pair. The bound is necessary for adjacent pairs
because they can survive together and their worst offsets extend to
the whole scheduled sequence.

The inherited terrain bound gives two affine-envelope tests for each
overlapping pair. The method constructs the exact envelope on each
support interval and verifies that the final forward map is concave.
Each supporting line of the forward map and its reflected inequality
then gives (x_j\le m x_i+c), with (m>0). The first and last
(r=k+1) centers must independently cover their corresponding map
edge. A continuum exclusion is available when the first center
cannot satisfy the lower gap and both overlap inequalities at the
first index gap of (r).

For general cases, the search uses two exact finite position problems.
The first seeks a witness on a 5 cm grid satisfying the original
inequalities. The relaxed problem includes the downward rounding
of every continuous solution. In it the forward affine intercept
gains (m h) for grid step (h), and the minimum adjacent gap
loses up to (h). An infeasible relaxed problem excludes all
continuous solutions for that count. The original residue bound
applies before the count search begins. Independently iterating
lower rather than upper constraints audits both finite problems.

The baseline measures distinct lateral viewpoints. A triangulation
accuracy guarantee still needs calibration, usable common image
features and control over viewing angles. Published terrain survey
experiments illustrate this gap between geometric overlap and
reconstruction completeness.
[High-relief field benchmark](https://www.mdpi.com/2072-4292/11/3/239)
