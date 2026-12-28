"""Verify the frozen loss-tolerant strip plan in a bounded two-owner tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_shared_offset_export import GUARD, OWNER, ROOT, digest, require

STUDY = OWNER / "successors/strip-drift-loss-v1"
VERIFIER = STUDY / "verification-v1.0.1"
RECEIPT = OWNER / "docs/results/2026/12-02/strip-shared-offset-verification.json"
OWNERS = {"sensing-aircraft", "drone-coordination"}
LOGICAL_LIMIT = 36 * 1024**2


def input_files(freeze_pin, study_pin, audit_pin):
    freeze = STUDY / "freeze.json"
    require(digest(ROOT / freeze) == freeze_pin, "pinned drift-loss method")
    method = json.loads((ROOT / freeze).read_text())
    require(digest(ROOT / RECEIPT) == method["shared_offset_receipt_sha256"], "pinned shared-offset receipt")
    paths = {Path(p): pin for p, pin in json.loads((ROOT / RECEIPT).read_text())["files_sha256"].items()}
    paths[RECEIPT] = method["shared_offset_receipt_sha256"]
    paths.update({STUDY / n: pin for n, pin in method["files_sha256"].items()})
    paths[freeze] = freeze_pin
    paths[STUDY / "results/study.json"] = study_pin
    first = STUDY / "results/first-attempt.json"
    paths[first] = digest(ROOT / first)
    audit_freeze = VERIFIER / "freeze.json"
    require(digest(ROOT / audit_freeze) == audit_pin, "pinned revised verification method")
    audit_method = json.loads((ROOT / audit_freeze).read_text())
    paths.update({VERIFIER / n: pin for n, pin in audit_method["files_sha256"].items()})
    paths[audit_freeze] = audit_pin
    for path in (Path(__file__).resolve(), ROOT / OWNER / "scripts/check_shared_offset_export.py"):
        paths[path.relative_to(ROOT)] = digest(path)
    return paths


def verify(freeze_pin, study_pin, audit_pin, runtimes):
    files = input_files(freeze_pin, study_pin, audit_pin)
    size = sum((ROOT / p).stat().st_size for p in files)
    require(size <= LOGICAL_LIMIT, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae01-drift-loss-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in files.items():
            src, dst = ROOT / path, stage / path
            require(src.resolve() == src and src.is_relative_to(ROOT) and path.parts[0] in OWNERS
                    and ".git" not in path.parts and digest(src) == pin, "confined verified source")
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "same staged source bytes")
        require({p.name for p in stage.iterdir()} == OWNERS and all(not (stage / r / ".git").exists() for r in OWNERS),
                "both Gitless repositories")
        audit, negatives = None, {}
        for action, runtime in runtimes.items():
            entry = ([str(STUDY / "run_drift_loss.py"), action] if action == "replay"
                     else [str(VERIFIER / "run_audit.py"), "--audit-sha256", audit_pin])
            cmd = [runtime, "-I", "-S", "-B", "-c", GUARD, str(ROOT), *entry,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            require(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                require(audit["status"] == "PASS" and audit["study_sha256"] == study_pin
                        and audit["verification_sha256"] == audit_pin, "same independent audit")
                wrong = cmd.copy()
                wrong[-5] = "0"*64
                refused = subprocess.run(wrong, cwd=stage, text=True, capture_output=True, timeout=30)
                require(refused.returncode != 0 and "pinned revised verification method" in refused.stderr,
                        "wrong verification pin unexpectedly admitted")
                negatives["audit_method"] = "wrong verification pin rejected"
                cmd[-1] = "0" * 64
                negatives[action] = "wrong study pin rejected"
            else:
                require(got.stdout.strip() == study_pin, "byte-identical drift-loss replay")
                cmd[-3] = "0" * 64
                negatives[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr, "wrong pin unexpectedly admitted")
            print(f"Gitless drift-loss {action} passed", file=sys.stderr, flush=True)
    require(not Path(tmp).exists() and all(digest(ROOT / p) == h for p, h in files.items()),
            "temporary export removed and original bytes retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "verification_sha256": audit_pin,
            "exact_replay": True,
            "independent_audit": audit, "wrong_pin_controls": negatives, "source_files": len(files), "logical_bytes": size,
            "logical_limit_bytes": LOGICAL_LIMIT, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 6,
            "staged_owners": sorted(OWNERS),
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256": {str(src): h for src, h in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--audit-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256, args.audit_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
