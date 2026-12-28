"""Replay the shared-offset study in a read-only two-owner source export."""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
OWNER = Path("sensing-aircraft")
STUDY = OWNER / "successors/strip-shared-offset-v1"
RECEIPT = OWNER / "docs/results/2026/11-28/strip-center-error-verification.json"
PARENT_EXPORT = Path("successors/strip-center-error-v1/results/export-manifest.json")

GUARD = r'''
import os, pathlib, runpy, socket, sys
original, entry, *args = sys.argv[1:]
root = pathlib.Path(original)
script = pathlib.Path(entry).resolve()
sys.path.insert(0, str(script.parent))
denied = {'os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link', 'os.symlink',
          'os.truncate', 'os.chmod', 'os.utime', 'os.system', 'subprocess.Popen', 'os.fork', 'os.posix_spawn'}

def original_path(value):
    return isinstance(value, (str, bytes, os.PathLike)) and pathlib.Path(os.fsdecode(value)).resolve().is_relative_to(root)

def guard(event, args):
    if event.startswith('socket.') or event in denied:
        raise PermissionError(event)
    if event == 'open':
        name, _, flags = args
        if original_path(name) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise PermissionError(event)
    if event in ('os.listdir', 'os.scandir') and original_path(args[0]):
        raise PermissionError(event)

sys.addaudithook(guard)
for probe in (socket.socket, lambda: socket.getaddrinfo('example.invalid', 443),
              lambda: (root / 'README.md').read_bytes(), lambda: pathlib.Path('probe').write_bytes(b'x'),
              lambda: pathlib.Path('probe-dir').mkdir(), lambda: os.system(':')):
    try:
        probe()
    except PermissionError:
        continue
    raise RuntimeError('isolation probe allowed')
sys.argv = [str(script), *args]
runpy.run_path(str(script), run_name='__main__')
'''


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def inputs(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    require(digest(ROOT / freeze) == freeze_pin, "pinned shared-bias method")
    method = json.loads((ROOT / freeze).read_text())
    require(digest(ROOT / RECEIPT) == method["center_error_receipt_sha256"], "pinned position receipt")
    old_files = json.loads((ROOT / RECEIPT).read_text())["files_sha256"]
    require(digest(ROOT / OWNER / PARENT_EXPORT) == old_files[str(PARENT_EXPORT)], "pinned two-owner export")
    paths = json.loads((ROOT / OWNER / PARENT_EXPORT).read_text())["files_sha256"]
    for path, pin in old_files.items():
        name = str(OWNER / path)
        require(name not in paths or paths[name] == pin, f"same source digests for {name}")
        paths[name] = pin
    paths[str(RECEIPT)] = method["center_error_receipt_sha256"]
    paths.update({str(STUDY / name): pin for name, pin in method["files_sha256"].items()})
    paths[str(freeze)] = freeze_pin
    paths[str(STUDY / "results/study.json")] = study_pin
    attempt = STUDY / "results/first-attempt.json"
    paths[str(attempt)] = digest(ROOT / attempt)
    paths[str(Path(__file__).resolve().relative_to(ROOT))] = digest(Path(__file__))
    return paths


def verify(freeze_pin, study_pin, runtimes):
    paths = inputs(freeze_pin, study_pin)
    size = 0
    with TemporaryDirectory(prefix="ae01-shared-offset-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for name, pin in paths.items():
            src, dst = ROOT / name, stage / name
            require(src.resolve() == src and src.is_relative_to(ROOT) and dst.resolve().is_relative_to(stage),
                    f"safe export path {name}")
            require(digest(src) == pin, f"unchanged input {name}")
            size += src.stat().st_size
            require(size <= 24 * 1024**2, "bounded hardlinked input stage")
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, f"unchanged staged input {name}")
        require(not any((stage / root / ".git").exists() for root in ("drone-coordination", OWNER)), "no Git metadata")
        audit = None
        refusals = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", GUARD, str(ROOT), str(STUDY / "run_shared.py"),
                   action, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0" * 64
                refusals[action] = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical shared-bias result")
                cmd[-3] = "0" * 64
                refusals[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=25)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong pin unexpectedly admitted")
    require(not stage.exists() and all(digest(ROOT / name) == pin for name, pin in paths.items()),
            "removed temporary export and unchanged source bytes")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "wrong_pin_controls": refusals,
            "source_files": len(paths), "logical_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "gitless": True, "denial_probes_per_execution": 6, "files_sha256": paths,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
