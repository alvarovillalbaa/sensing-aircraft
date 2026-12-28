from contextlib import redirect_stdout
from io import StringIO
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from terrain_binding import replay_terrain


class TerrainReplayTests(unittest.TestCase):
    def test_exact_frozen_replay_with_one_ulp_tangent_difference(self):
        repo = Path(__file__).resolve().parents[2]
        native_tangent = math.tan
        pinned = float.fromhex("0x1.853982d11be38p-1")

        def shifted_tangent(angle):
            if angle == 1.3 / 2:
                return math.nextafter(pinned, math.inf)
            return native_tangent(angle)

        args = ["run.py", "replay", "--freeze-sha256",
                "0626682bacf15401e1d6820a07e6981ce018d3dec1db9b529f48f6a553a7ec90"]
        output = StringIO()
        with (patch.object(math, "tan", shifted_tangent), patch.object(sys, "argv", args),
              patch.object(sys, "path", list(sys.path)), redirect_stdout(output)):
            self.assertNotEqual(math.tan(1.3 / 2), pinned)
            replay_terrain(repo)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
