"""Verify the frozen scientific capture with the versioned audit method."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SCIENCE = HERE.parent
sys.path.insert(0, str(SCIENCE))
import run_drift_loss as study
from run_drift_loss import claim, read, require, serialized, sha

METHOD = HERE / "freeze.json"
FILES = ("README.md", "first-export-attempts.json", "audit_refined.py", "run_audit.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true")
    parser.add_argument("--producer-root", type=Path, default=study.OWNER.parent / "drone-coordination")
    parser.add_argument("--audit-sha256")
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    failure = read(HERE / "first-export-attempts.json")
    require(failure["scientific_freeze_sha256"] == args.freeze_sha256 and
            failure["scientific_capture_sha256"] == args.study_sha256, "pinned original study and failed proof attempts")
    seal = {"verification": "ae01/strip-drift-loss/verification/1.0.1",
            "scientific_freeze_sha256": args.freeze_sha256, "scientific_capture_sha256": args.study_sha256,
            "files_sha256": {name: sha(HERE / name) for name in FILES}}
    if args.seal:
        claim(METHOD, seal)
        print(sha(METHOD))
        return
    require(sha(METHOD) == args.audit_sha256 and read(METHOD) == seal, "pinned revised verification method")
    plan, context, prior, frozen = study.bind(args.producer_root)
    require(sha(study.FREEZE) == args.freeze_sha256 and read(study.FREEZE) == frozen, "pinned original numerical method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, captured = study.OUT / "first-attempt.json", study.OUT / "study.json"
    require(read(first) == marker and sha(captured) == args.study_sha256, "pinned original numerical capture")
    from audit_refined import audit
    receipt = audit(plan, context, prior, read(captured), marker)
    sys.stdout.buffer.write(serialized(receipt | marker | {"study_sha256": args.study_sha256,
                            "verification_sha256": args.audit_sha256, "verification": seal["verification"]}))


if __name__ == "__main__":
    main()
