"""Read-only released FND-01 validator; never installs dependencies."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from study import ROOT


def check(repository):
    sys.path.insert(0, str(repository.resolve() / "src"))
    from research_contracts import validate, validate_bundle
    count = 0
    for path in sorted((ROOT / "results/contracts").glob("*.json")):
        if path.name == "bundle.json": continue
        kind = "artifact" if path.name.endswith(".artifact.json") else "result" if path.name.endswith(".result.json") else path.stem
        errors = validate(json.loads(path.read_text()), kind, root=ROOT)
        if errors: raise ValueError((path.name, errors))
        count += 1
    bundle = json.loads((ROOT / "results/contracts/bundle.json").read_text())
    errors = validate_bundle(bundle, root=ROOT)
    if errors: raise ValueError(errors)
    bad = deepcopy(bundle); bad["result"]["arm_id"] = "unknown"
    assert validate_bundle(bad, root=ROOT)
    artifact = json.loads((ROOT / "results/contracts/vehicle-cards.artifact.json").read_text())
    bad = deepcopy(artifact); bad["payload_sha256"] = "0" * 64
    assert validate(bad, "artifact", root=ROOT)
    bad = deepcopy(artifact); bad["payload_path"] = "../escape.json"
    assert validate(bad, "artifact", root=ROOT)
    return {"FND01_envelopes": count, "linked_bundle": "PASS", "tamper_rejections": 3,
            "dependency_use": "Existing read-only validator environment, no installation"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--contracts-repo", type=Path, required=True)
    print(json.dumps(check(p.parse_args().contracts_repo)))
