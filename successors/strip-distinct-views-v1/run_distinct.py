"""Screen the exact continuum count with inner and outer position lattices."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from math import floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PREVIOUS = HERE.with_name("strip-drift-loss-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/strip-drift-loss-verification.json"
TOOL = OWNER/"scripts/check_distinct_views_export.py"
OUT = HERE/"results"
FREEZE = HERE/"freeze.json"
sys.path.insert(0,str(PREVIOUS))
import run_drift_loss as antecedent
from run_drift_loss import TARGET, claim, read, require, serialized, sha, terrain
from placement import boxes, edge_obstruction, greatest, lattice, support


def bind(producer):
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    require(plan["drift_loss_receipt_sha256"]==sha(RECEIPT)
            and receipt["status"]==receipt["independent_audit"]["status"]=="PASS","pinned drift/loss verification")
    roots = {"sensing-aircraft":OWNER,"drone-coordination":producer}
    for key,pin in receipt["files_sha256"].items():
        name,relative=key.split("/",1)
        require(sha(roots[name]/relative)==pin,"same verified predecessor payload")
    old_plan,context,_,method = antecedent.bind(producer)
    source = PREVIOUS/"results/study.json"
    saved = read(source)
    require(read(PREVIOUS/"freeze.json")==method and sha(source)==receipt["study_sha256"]
            and sha(PREVIOUS/"freeze.json")==saved["freeze_sha256"]==receipt["freeze_sha256"],
            "same frozen drift/loss result")
    require(plan["primary_slope"]==old_plan["primary_slope"] and plan["position_card"]==old_plan["primary_card"]
            and plan["drift_fraction"] in old_plan["step_fractions_of_maximum"]
            and plan["loss_counts"]==old_plan["maximum_missing_passes"],"matched predecessor cohort")
    files = ("README.md","protocol.json","run_distinct.py","placement.py","audit_distinct.py")
    own = {str(p.relative_to(ROOT)):sha(p) for p in (RECEIPT,TOOL,OWNER/"scripts/check_shared_offset_export.py")}
    freeze = {"study":plan["study"],"files_sha256":{p:sha(HERE/p) for p in files},
              "bound_workspace_sha256":receipt["files_sha256"]|own}
    return plan,context,saved,freeze


def disposition(n0,r,a,b,left,right,gap,grid,maps):
    ceiling = 1+floor((b-a)/gap)
    first = edge_obstruction(a,b,left,gap,maps[-1],r)
    if first is not None or n0>ceiling:
        return {"status":first or "total_span_excluded","count_ceiling":ceiling}
    regimes = tuple(lattice(maps,gap,grid,relaxed) for relaxed in (True,False))
    low,attempted = None,[]
    for n in range(n0,ceiling+1):
        sizes = [boxes(n,r,a,b,left,right,grid,relaxed) for relaxed in (True,False)]
        relax = greatest(*sizes[0],*regimes[0]) is not None
        attempted.append([n,relax])
        if not relax:
            continue
        low = n if low is None else low
        witness = greatest(*sizes[1],*regimes[1])
        if witness is not None:
            return {"status":"exact_minimum" if low==n else "bounded_minimum","count_ceiling":ceiling,
                    "lower_count":low,"sufficient_count":n,"witness_centres_m":[x*grid for x in witness],
                    "relaxed_count_attempts":attempted}
    if low is None:
        return {"status":"all_counts_excluded","count_ceiling":ceiling,"relaxed_count_attempts":attempted}
    return {"status":"unresolved","count_ceiling":ceiling,"lower_count":low,"relaxed_count_attempts":attempted}


def totals(rows,plan):
    summary = {}
    for base in plan["minimum_baseline_to_height"]:
        for r in map(str,plan["loss_counts"]):
            values = [row["baseline_ratios"][base][r] for row in rows]
            summary[f"{base}:{r}"] = {"statuses":dict(Counter(v["status"] for v in values)),
                "inherited_lower_passes":sum(v["inherited_minimum"] for v in values),
                "upper_passes_among_certified_cases":sum(v.get("sufficient_count",0) for v in values),
                "inherited_minima_attained":sum(v.get("sufficient_count")==v["inherited_minimum"] for v in values)}
    return summary


def run(plan,context,old,marker):
    optics,layouts,sensors,_,earlier,cards,_ = context
    slope = Q(plan["primary_slope"])
    card,frac = plan["position_card"],plan["drift_fraction"]
    e = cards[card]
    d = 2*e*Q(frac)
    grid = Q(plan["position_grid_m"])
    roll = Q(optics["roll_tangent_abs"])
    rows = []
    get_lines = cache(terrain.candidate_lines)
    for native,saved in zip(earlier["rows"],old["rows"],strict=True):
        tag = {k:native[k] for k in ("world_id","family","sensor")}
        require(all(saved[k]==v for k,v in tag.items()),"same paired layout and camera")
        require(native["conditions"][f"{slope}:{TARGET}"]["status"]=="certified","admitted parent terrain")
        width,height,q = layouts[tag["world_id"],tag["family"]]
        tangent = sensors[tag["sensor"]]
        ray = (tangent-roll)/(1+tangent*roll)
        radius = width/2
        cap,grade = ray*height,ray*slope
        edge = -radius+ray*(height-slope*radius)-e
        a,b = -radius+e,radius-e
        require(a<edge<0<-edge<b,"nontrivial protected edge domain")
        original = get_lines(q,cap,grade,(-radius,radius))
        hulls,maps = zip(*(support(original,radius,e,min(t*d,2*e)) for t in range(1,max(plan["loss_counts"])+2)))
        prior = saved["conditions"][str(slope)][card]["plans"][frac]
        outcomes = {}
        for key in plan["minimum_baseline_to_height"]:
            baseline = height*Q(key)
            minimum = baseline+d
            outcomes[key] = {}
            for loss in plan["loss_counts"]:
                status = prior[str(loss)]
                require(status["status"]=="certified" and status["minimum_passes"]>=2*(loss+1),"inherited residue lower bound")
                n0 = status["minimum_passes"]
                outcomes[key][str(loss)] = {"inherited_minimum":n0,"required_actual_baseline_m":baseline,
                    **disposition(n0,loss+1,a,b,edge,-edge,minimum,grid,maps[:loss+1])}
        rows.append(tag | {"affine_pieces_by_gap":hulls,"baseline_ratios":outcomes})
    require(len(rows)==36,"complete inherited layout cohort")
    return marker | {"rows":rows,"summary":totals(rows,plan)}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--producer-root",type=Path,default=ROOT/"drone-coordination")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args=cli.parse_args()
    plan,context,old,method=bind(args.producer_root)
    if args.action=="seal":
        require(not OUT.exists(),"fresh distinct-view study")
        claim(FREEZE,method)
        print(sha(FREEZE))
        return
    require(read(FREEZE)==method and sha(FREEZE)==args.freeze_sha256,"pinned distinct-view freeze")
    marker={"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,result=OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        require(read(first)==marker and sha(result)==args.study_sha256,"pinned first distinct-view outcome")
    if args.action=="audit":
        from audit_distinct import audit
        info=audit(plan,context,old,marker,read(result))
        sys.stdout.buffer.write(serialized(info|{"study_sha256":args.study_sha256}))
        return
    value=run(plan,context,old,marker)
    if args.action=="capture":
        claim(result,value)
    else:
        require(result.read_bytes()==serialized(value),"byte-identical distinct-view replay")
    print(sha(result))


if __name__=="__main__":
    main()
