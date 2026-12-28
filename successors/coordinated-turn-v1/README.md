# Coordinated sustained-turn envelope v1

This AE-01 successor replaces a flat turn-power multiplier with level-turn force
balance, induced drag and turn stall margin for a declared circular air-relative
motion. It also finds a conservative continuous speed interval under authored
stall, load-factor and steady bus-power constraints. Its original48design cards
remain hypothetical, and its load-factor cap is not a structural allowable.

The [protocol](protocol.json) registers144envelopes and432point states before
capture. [Source contract](source-contract.json) distinguishes cited equations
from invented aircraft coefficients. [Inputs](inputs.json) retain all48designs,
three radii and all source hashes. No legacy file or result is rewritten.

Primary calculations use Decimal80. The separate checker imports no primary
code: it uses rational lift-vector components and its own pi calculation, then
checks continuous interval certificates as well as each reported point. The
1e-40m/s inset is a numerical enclosure device, not a physical uncertainty.

Run from this directory using an existing Python3.11+ runtime:

```
python3 -B -m unittest discover -s tests
python3 -B study.py seal
python3 -B study.py capture --freeze-sha256 HASH
python3 -B study.py replay --freeze-sha256 HASH
python3 -B independent.py --freeze-sha256 HASH --study-sha256 HASH
```

Capture is exclusive and occurs once. Replay compares all first report bytes;
the independent command is read-only and emits its audit to stdout. Failed
attempts cannot be restarted. Inspect the frozen source and first outputs before
reusing any reference. Nothing supplies a complete flight/mission feasibility
claim, corrected optimizer selection, empirical calibration or flight authority.
