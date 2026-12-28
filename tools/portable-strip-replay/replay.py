"""Replay frozen strip studies using portable staging and pinned optics."""

import argparse
import errno
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch

from terrain_binding import replay_terrain


EXPORTERS = (
    "check_shared_offset_export.py", "check_drift_loss_export.py",
    "check_distinct_views_export.py", "check_distinct_refine_export.py",
)


def main():
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    workspace = repo.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-root", type=Path, default=Path(tempfile.gettempdir()))
    parser.add_argument("entry", choices=("terrain", *EXPORTERS))
    parser.add_argument("entry_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    if args.entry == "terrain":
        if not args.entry_args or args.entry_args[0] != "replay":
            parser.error("terrain accepts the archived replay action only")
        with patch.object(sys, "argv", ["run.py", *args.entry_args]):
            replay_terrain(repo)
        return

    stage_root = args.stage_root.resolve()
    if (not stage_root.is_dir() or stage_root.is_relative_to(workspace)
            or stage_root.stat().st_dev != workspace.stat().st_dev):
        parser.error("stage root must exist outside the workspace on the same filesystem")

    scripts = repo / "scripts"
    exporter = scripts / args.entry
    original_guard = runpy.run_path(str(scripts / "check_shared_offset_export.py"))["GUARD"]
    binding = (here / "terrain_binding.py").read_text()
    bootstrap = (
        f"_binding = {{'__name__': 'portable_terrain_binding'}}\nexec({binding!r}, _binding)\n"
        "_binding['install'](_binding['Path'].cwd() / 'sensing-aircraft')\n"
    )
    temporary_directory = tempfile.TemporaryDirectory
    run = subprocess.run

    def stage_directory(*positional, dir=None, **options):
        if dir == "/private/tmp":
            dir = stage_root
        return temporary_directory(*positional, dir=dir, **options)

    def run_worker(command, *positional, **options):
        if (len(command) > 5 and list(command[1:5]) == ["-I", "-S", "-B", "-c"]
                and command[5] == original_guard):
            command = [*command[:5], bootstrap + original_guard, *command[6:]]
        return run(command, *positional, **options)

    try:
        with (patch.object(tempfile, "TemporaryDirectory", stage_directory),
              patch.object(subprocess, "run", run_worker),
              patch.object(sys, "argv", [str(exporter), *args.entry_args]),
              patch.object(sys, "path", [str(scripts), *sys.path])):
            runpy.run_path(str(exporter), run_name="__main__")
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise
        parser.exit(1, "Stage root and all export inputs must use the same filesystem.\n")


if __name__ == "__main__":
    main()
