# Drift-loss verification 1.0.1

The [first export attempts](first-export-attempts.json) retain
the logical-size refusal and the 600-second audit timeout.
The numerical protocol and first capture are the inputs to
this verification pass.

The earlier two-owner receipt binds independently verified
geometries at three matched drift fractions. Equality of the
pair projections allows this auditor to reuse those exact
placements, and all fractions agree at zero absolute radius.
Novel placements use the independent exact terrain-polygon
clipping routine. A smaller requested strip limit can reuse
the exact prefix of a previously checked greedy placement.
All integer threshold decisions and scheduled pass counts are
reconstructed.

Each certified component has at least two strictly increasing
centers with both overlap inequalities. At each center,
either the preceding or the following transition and
monotonicity of the forward and reflected bounds imply
overlap for its repeated block. The auditor checks this
condition on the verified component instead of solving a
second polygon at every repeated position.
