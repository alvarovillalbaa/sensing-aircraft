"""Freeze, execute and replay a bounded deterministic AE-01 study."""
import argparse
import csv
import gzip
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import time

from sensing_aircraft import evaluate, optimize
from sensing_aircraft.cards import catalog, mission, uncertainty_cases, failure_cases

ROOT = Path(__file__).resolve().parents[1]


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def digest(data): return hashlib.sha256(data).hexdigest()


def sha(path): return digest((ROOT / path).read_bytes())


def load_study(stage):
    return json.loads(gzip.decompress((ROOT / f"results/{stage}/study.json.gz").read_bytes()))


def write(path, value):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded(value))


def source_hashes():
    paths = [p for prefix in ("src", "tests/unit") for p in (ROOT / prefix).rglob("*.py")]
    paths += [ROOT / "scripts" / name for name in ("study.py", "analyze.py", "verify.py")]
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def check_freeze(stage):
    f = json.loads((ROOT / f"experiments/{stage}-freeze.json").read_text())
    for path, expected in f["hashes"].items():
        if sha(path) != expected: raise ValueError(f"frozen input changed: {path}")
    return f


def freeze(stage):
    out = ROOT / f"experiments/{stage}-freeze.json"
    if out.exists(): raise ValueError("freeze is immutable")
    files = source_hashes()
    files[f"experiments/{stage}-protocol.json"] = sha(f"experiments/{stage}-protocol.json")
    for path in ("component_cards/catalog.json", "environment.json", f"missions/{stage}.json.gz"):
        files[path] = sha(path)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip():
        raise ValueError("commit source before freezing")
    write(out, {"stage": stage, "frozen_at": datetime.now(timezone.utc).isoformat(), "code_revision": revision, "hashes": files})


def compact(r):
    return {k: v for k, v in r.items() if k not in {"route", "power_series"}}


def scenarios(protocol):
    families = ["square", "corridor", "patchwork"]
    for index, world in enumerate(protocol["world_ids"]):
        family = families[index % 3]
        for wind in protocol["winds_m_s"]:
            for duration in protocol["durations_s"]:
                yield mission(world, family, wind, duration)


def run(stage):
    check_freeze(stage)
    p = json.loads((ROOT / f"experiments/{stage}-protocol.json").read_text())
    c = json.loads((ROOT / "component_cards/catalog.json").read_text())
    candidate_rows, outcomes, refinements, selections = [], [], [], []
    for m in scenarios(p):
        search = optimize(m, c)
        context = {"mission_id": m["mission_id"], "world_id": m["world_id"], "family": m["family"]}
        for i, r in enumerate(search["rows"]):
            candidate_rows.append(dict(context, **compact(r), frontier=i in search["frontier_indices"]))
        for arm, selected in search["selected"].items():
            selections.append(dict(context, arm=arm, selected=selected["design"] if selected else None,
                                   solver=search["solver"]))
            cases = {**{f"uncertainty:{k}": v for k, v in uncertainty_cases().items()},
                     **{f"fault:{k}": v for k, v in failure_cases().items()}}
            for case, factors in cases.items():
                row = compact(evaluate(m, c, selected["design"], factors=factors)) if selected else {
                    "status": "unattempted", "reasons": ["no_nominal_feasible_design"]}
                outcomes.append(dict(context, **row, arm=arm, case=case))
            if arm == "joint":
                for duty in ["continuous", "gated"]:
                    row = compact(evaluate(m, c, selected["design"], duty=duty)) if selected else {
                        "status": "unattempted", "reasons": ["no_nominal_feasible_design"]}
                    outcomes.append(dict(context, **row, arm=arm, case="ablation:" + duty))
            if selected:
                a = evaluate(m, c, selected["design"], step_s=30)
                b = evaluate(m, c, selected["design"], step_s=15)
                d = evaluate(m, c, selected["design"], step_s=7.5)
                margin = min(abs(a["energy_margin_Wh"]), abs(b["energy_margin_Wh"]), abs(d["energy_margin_Wh"]))
                error = abs(b["energy_Wh"] - d["energy_Wh"])
                refinements.append(dict(context, arm=arm, coarse_Wh=a["energy_Wh"], medium_Wh=b["energy_Wh"],
                                        fine_Wh=d["energy_Wh"], relative_change=error / d["energy_Wh"],
                                        decision_margin_Wh=margin, resolved=error < margin and error / d["energy_Wh"] <= .02,
                                        statuses=[a["status"], b["status"], d["status"]]))
    if len(candidate_rows) + len(outcomes) > p["max_rows"]: raise ValueError("study budget exceeded")
    return {"protocol_id": p["protocol_id"], "candidate_rows": candidate_rows,
            "outcomes": outcomes, "selections": selections, "refinement": refinements,
            "counts": {"scenarios": len(selections) // 3, "candidate_evaluations": len(candidate_rows),
                       "scheduled_outcomes": len(outcomes), "selected_design_refinements": len(refinements),
                       "synthetic_worlds": len(p["world_ids"]), "provider_calls": 0, "purchased_spend_EUR": 0}}


def execute(stage, replay=False):
    started = time.monotonic()
    result = run(stage)
    dest = ROOT / f"results/{stage}/study.json.gz"
    if replay:
        if encoded(result) != gzip.decompress(dest.read_bytes()): raise ValueError("replay differs")
    else:
        if dest.exists(): raise ValueError("original outcomes are immutable; use replay or new protocol")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(gzip.compress(encoded(result), mtime=0))
        write(f"results/{stage}/execution.json", {"started_at": datetime.now(timezone.utc).isoformat(),
              "elapsed_s": time.monotonic() - started, "python": platform.python_version(),
              "counts": result["counts"], "study_sha256": digest(encoded(result))})
    print(json.dumps({"stage": stage, "replay": replay, **result["counts"]}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["freeze", "run", "replay"])
    p.add_argument("stage", choices=["pilot", "main"])
    a = p.parse_args()
    freeze(a.stage) if a.action == "freeze" else execute(a.stage, a.action == "replay")
