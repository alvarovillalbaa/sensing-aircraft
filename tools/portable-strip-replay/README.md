# Portable replay of frozen strip studies

This procedure reads the camera half-tangents recorded in the frozen protocol.
It checks the original runner, protocol and camera catalogue against their pins.
The original study still checks its freeze and input bytes, and replay compares
the result byte for byte with the archived result.

```sh
python3.12 -B tools/portable-strip-replay/replay.py terrain replay \
  --freeze-sha256 0626682bacf15401e1d6820a07e6981ce018d3dec1db9b529f48f6a553a7ec90
```

For a Gitless export, pass the recorded exporter's script name and arguments
from its verification receipt. The launcher supports the shared-offset,
drift-loss, distinct-views and distinct-refinement exporters. It keeps their
input pins, subprocess isolation checks and independent audits.

```sh
python3.12 -B tools/portable-strip-replay/replay.py check_shared_offset_export.py --help
```

The system temporary directory is the default stage location. Pass
`--stage-root` before the exporter name when that directory lies on a different
filesystem. The stage root must be outside the owner workspace and on the same
filesystem as all pinned inputs so the exporter can use hard links.
