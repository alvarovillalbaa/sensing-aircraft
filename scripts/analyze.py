"""Paired world-cluster summaries, complete denominators and portable figures."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
import math
import random
import statistics
from xml.sax.saxutils import escape
from study import ROOT, load_study, encoded


def paired(values):
    groups = defaultdict(list)
    for world, value in values: groups[world].append(value)
    means = [statistics.mean(x) for x in groups.values()]
    if not means: return {"pairs": 0, "worlds": 0, "mean": None, "interval_97_5": None}
    rng = random.Random(811)
    draws = sorted(statistics.mean(rng.choices(means, k=len(means))) for _ in range(2000))
    return {"pairs": len(values), "worlds": len(means), "mean": statistics.mean(means),
            "interval_97_5": [draws[24], draws[1974]],
            "method": "2000 paired whole-world bootstrap draws; equal world weight; Bonferroni 97.5% interval for two hypotheses; conditional synthetic layout sampling only"}


def summarize(s):
    rows = s["outcomes"]
    lookup = {(r["mission_id"], r["case"], r["arm"]): r for r in rows}
    scenarios = {r["mission_id"]: r for r in rows}
    h1, h2, coverage = [], [], True
    for mid, context in scenarios.items():
        j, seq = (lookup[mid, "uncertainty:nominal", arm] for arm in ("joint", "sequential"))
        if j["status"] == seq["status"] == "feasible":
            h1.append((context["world_id"], j["mass"]["total"] - seq["mass"]["total"]))
        a, b = (lookup[mid, "ablation:" + duty, "joint"] for duty in ("continuous", "gated"))
        if a["status"] != "unattempted" and b["status"] != "unattempted":
            coverage &= b["quality"]["accepted_coverage"] >= a["quality"]["accepted_coverage"]
            if a["status"] == b["status"] == "feasible":
                h2.append((context["world_id"], (a["energy_per_accepted_km2"] - b["energy_per_accepted_km2"]) / a["energy_per_accepted_km2"]))
    a, b = paired(h1), paired(h2)
    nominal_completion = {arm: sum(r["arm"] == arm and r["case"] == "uncertainty:nominal" and r["status"] == "feasible" for r in rows) for arm in ("fixed", "sequential", "joint")}
    duty_completion = {duty: sum(r["case"] == "ablation:" + duty and r["status"] == "feasible" for r in rows) for duty in ("continuous", "gated")}
    a["conclusion"] = "not_estimated" if a["mean"] is None else "supported" if a["interval_97_5"][1] < -.05 and nominal_completion["joint"] >= nominal_completion["sequential"] else "unsupported" if a["interval_97_5"][0] >= 0 else "imprecise"
    b["conclusion"] = "not_estimated" if b["mean"] is None else "supported" if b["interval_97_5"][0] > .01 and coverage and duty_completion["gated"] >= duty_completion["continuous"] else "unsupported" if b["interval_97_5"][1] <= 0 or not coverage else "imprecise"
    a.update(unit="kg", direction="joint minus sequential; negative favors joint", missing_pairs=len(scenarios) - len(h1))
    b.update(unit="fraction", direction="continuous minus gated / continuous; positive favors gating", missing_pairs=len(scenarios) - len(h2), coverage_not_lower=coverage)
    counts = defaultdict(Counter)
    sensitivity = defaultdict(list)
    robust = Counter()
    for r in rows:
        counts[r["arm"] + "/" + r["case"]][r["status"]] += 1
        if r["case"].startswith("uncertainty:") and "energy_Wh" in r:
            nominal = lookup[r["mission_id"], "uncertainty:nominal", r["arm"]]
            sensitivity[r["case"]].append(r["energy_Wh"] / nominal["energy_Wh"] - 1)
    for r in s["selections"]:
        if all(lookup[r["mission_id"], "uncertainty:" + case, r["arm"]]["status"] == "feasible" for case in ("nominal", "adverse", "favorable")):
            robust[r["arm"]] += 1
    return {"protocol_id": s["protocol_id"], "counts": s["counts"], "H1": a, "H2": b,
            "nominal_completion": nominal_completion, "duty_completion": duty_completion,
            "status_counts": dict(counts), "robust_selected_designs": dict(robust),
            "sensitivity_mean_relative_energy": {k: statistics.mean(v) for k, v in sensitivity.items()},
            "candidate_status_counts": dict(Counter(r["status"] for r in s["candidate_rows"])),
            "frontier_points": sum(r["frontier"] for r in s["candidate_rows"]),
            "refinement_max_relative_change": max(r["relative_change"] for r in s["refinement"]),
            "refinement_all_resolved": all(r["resolved"] for r in s["refinement"]),
            "limits": ["No component calibration, measured aircraft or independent physical validation.",
                       "Intervals quantify conditional layout variation, not model discrepancy or aircraft reliability.",
                       "Missing/infeasible pairs excluded only from conditional effects, retained in scheduled denominators.",
                       "Two hypotheses use Bonferroni 97.5% intervals; this remains bounded synthetic research, not powered physical confirmation."]}


def csv_bytes(fields, rows):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    w.writeheader(); w.writerows(rows)
    return out.getvalue().encode()


def render(stage):
    s = load_study(stage)
    a = summarize(s)
    summary = []
    for r in s["outcomes"]:
        summary.append({"mission_id": r["mission_id"], "family": r["family"], "world_id": r["world_id"],
                        "arm": r["arm"], "case": r["case"], "status": r["status"],
                        "mass_kg": r.get("mass", {}).get("total", ""), "energy_Wh": r.get("energy_Wh", ""),
                        "coverage": r.get("quality", {}).get("accepted_coverage", ""),
                        "reasons": ";".join(r["reasons"])})
    frontier = [{"mission_id": r["mission_id"], "mass_kg": r["mass"]["total"], "energy_Wh": r["energy_Wh"],
                 **r["design"]} for r in s["candidate_rows"] if r["frontier"]]
    colors = {"square": "#1b6b93", "corridor": "#ae445a", "patchwork": "#437c49"}
    dots = []
    for r in s["candidate_rows"]:
        if not r["frontier"]: continue
        x, y = 60 + r["mass"]["total"] * 65, 440 - r["energy_Wh"] * .65
        dots.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="2" fill="{colors[r["family"]]}"/>')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="520" viewBox="0 0 900 520"><rect width="900" height="520" fill="white"/><g font-family="sans-serif" fill="#223344"><text x="30" y="30">AE-01 synthetic feasible mass–energy frontiers (all missions)</text><path d="M60 60V440H820" fill="none" stroke="#223344"/><text x="400" y="490">Installed mass [kg], x = 60 + 65 × kg</text><text x="65" y="60">Mission energy [Wh], y = 440 - 0.65 × Wh</text><text x="65" y="465">Blue: square; red: corridor; green: patchwork. Uncalibrated geometric proxies.</text></g>' + ''.join(dots) + '</svg>\n'
    bars = []
    for i, (label, value) in enumerate(a["sensitivity_mean_relative_energy"].items()):
        y = 75 + i * 70
        x = 450 + min(0, value * 500)
        bars.append(f'<text x="20" y="{y+20}">{escape(label)}</text><rect x="{x:.3f}" y="{y}" width="{abs(value)*500:.3f}" height="30" fill="#1b6b93"/><text x="700" y="{y+20}">{100*value:.2f}%</text>')
    sensitivity = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="340"><rect width="900" height="340" fill="white"/><g font-family="sans-serif"><text x="20" y="30">Correlated corner energy sensitivity; uncalibrated ranges</text><path d="M450 50V300" stroke="black"/>' + ''.join(bars) + '</g></svg>\n'
    return {f"reports/{stage}/analysis.json": encoded(a),
            f"reports/{stage}/comparison.csv": csv_bytes(list(summary[0]), summary),
            f"reports/{stage}/frontier.csv": csv_bytes(list(frontier[0]), frontier),
            f"reports/{stage}/frontier.svg": svg.encode(),
            f"reports/{stage}/sensitivity.svg": sensitivity.encode()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("stage", choices=["pilot", "main"]); p.add_argument("--check", action="store_true")
    args = p.parse_args()
    for path, data in render(args.stage).items():
        dest = ROOT / path
        if args.check:
            if dest.read_bytes() != data: raise ValueError(f"regeneration differs: {path}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    print(json.dumps(summarize(load_study(args.stage))))
