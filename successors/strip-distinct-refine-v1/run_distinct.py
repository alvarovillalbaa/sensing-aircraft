"""Close the one-count brackets without changing the registered geometry."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
ROOT=OWNER.parent
PREVIOUS=HERE.with_name("strip-distinct-views-v1")
RECEIPT=OWNER/"docs/results/2026/12-02/strip-distinct-views-first-verification.json"
TOOL=OWNER/"scripts/check_distinct_refine_export.py"
OUT=HERE/"results"
FREEZE=HERE/"freeze.json"
sys.path.insert(0,str(PREVIOUS))
from run_distinct import bind as bind_first,claim,read,require,serialized,sha
from placement import boxes,greatest,lattice
from audit_distinct import least


def bind(producer):
    extension=read(HERE/"protocol.json")
    receipt=read(RECEIPT)
    require(extension["initial_receipt_sha256"]==sha(RECEIPT)
            and receipt["status"]==receipt["independent_audit"]["status"]=="PASS","pinned first receipt")
    parents=receipt["files_sha256"]
    roots={"sensing-aircraft":OWNER,"drone-coordination":producer}
    for file,h in parents.items():
        name,relative=file.split("/",1)
        require(sha(roots[name]/relative)==h,"same first payload")
    plan,context,_,m=bind_first(producer)
    p=PREVIOUS/"results/study.json"
    data=read(p)
    require(sha(p)==receipt["study_sha256"] and read(PREVIOUS/"freeze.json")==m
            and sha(PREVIOUS/"freeze.json")==data["freeze_sha256"]==receipt["freeze_sha256"],"same first outcome")
    method={"study":extension["study"],"files_sha256":{p:sha(HERE/p) for p in ("README.md","protocol.json","run_distinct.py")},
            "bound_workspace_sha256":parents|{str(p.relative_to(ROOT)):sha(p) for p in (RECEIPT,TOOL)}}
    return extension,plan,context,data,method


def restrict(lo,hi,inequalities):
    """Intersect the current interval with m x + c >= 0."""
    for m,c in inequalities:
        if m>0:
            lo=max(lo,-c/m)
        elif m<0:
            hi=min(hi,-c/m)
        elif c<0:
            return None
    return (lo,hi) if lo<=hi else None


def suffix(n,a,b,edge,gap,maps):
    back=[(-edge,b)]
    for i in range(n-2,-1,-1):
        l,u=back[-1]
        hi=min(edge if i==0 else b,u-gap)
        accepted=restrict(a,hi,[(m,c-l) for m,c in maps]+[(m-1,c-gap) for m,c in maps])
        if accepted is None:
            return None
        back.append(accepted)
    route=[back[-1][1]]
    for lo,hi in reversed(back[:-1]):
        value=min(hi,min(m*route[-1]+c for m,c in maps))
        require(value>=max(lo,route[-1]+gap),"overlap and baseline suffix witness")
        route.append(value)
    return route


def prefix_exists(n,a,b,edge,gap,maps):
    l,u=a,edge
    for j in range(1,n):
        next_l=max(a,l+gap,-edge if j==n-1 else a)
        next_u=min(b,min(m*u+c for m,c in maps))
        projected=[(m-1,c-m*gap) for m,c in maps]
        accepted=restrict(next_l,next_u,projected)
        if accepted is None:
            return False
        l,u=accepted
    return True


def compute(inputs,marker,saved=None):
    extension,plan,context,data,_=inputs
    optics,layouts,sensors,_,_,cards,_=context
    slope=Q(plan["primary_slope"])
    roll=Q(optics["roll_tangent_abs"])
    e=cards[plan["position_card"]]
    d=2*e*Q(plan["drift_fraction"])
    results=[]
    for row in data["rows"]:
        tag={k:row[k] for k in ("world_id","family","sensor")}
        width,height,_=layouts[tag["world_id"],tag["family"]]
        tangent=sensors[tag["sensor"]]
        ray=(tangent-roll)/(1+tangent*roll)
        a,b=-width/2+e,width/2-e
        edge=-width/2+ray*(height-slope*width/2)-e
        maps=[]
        for pieces in row["affine_pieces_by_gap"]:
            f={(Q(m),Q(c)) for _,_,m,c in pieces}
            maps.append(sorted(f | {(1/m,c/m) for m,c in f}))
        for ratio,group in row["baseline_ratios"].items():
            for loss,prior in group.items():
                if prior["status"]!="bounded_minimum":
                    continue
                r=int(loss)+1
                gap=height*Q(ratio)+d
                smaller=prior["lower_count"]
                larger=prior["sufficient_count"]
                require(larger==smaller+1,"adjacent count interval")
                out=tag|{"baseline_ratio":ratio,"losses":int(loss),"old_count_bracket":[smaller,larger],
                         "attempts":[],"status":"unresolved","minimum_count":None}
                if r==1:
                    route=suffix(smaller,a,b,edge,gap,maps[0])
                    available=route is not None
                    if saved is not None:
                        require(available==prefix_exists(smaller,a,b,edge,gap,maps[0]),"independent exact prefix agrees")
                    out.update(status="exact_continuous",minimum_count=smaller if available else larger,
                               witness_centres_m=route)
                else:
                    for token in extension["missing_capture_position_grids_m"]:
                        h=Q(token)
                        relaxed=greatest(*boxes(smaller,r,a,b,edge,-edge,h,True),*lattice(maps[:r],gap,h,True))
                        inner=greatest(*boxes(smaller,r,a,b,edge,-edge,h,False),*lattice(maps[:r],gap,h,False))
                        if saved is not None:
                            require((relaxed is not None)==least(*boxes(smaller,r,a,b,edge,-edge,h,True),*lattice(maps[:r],gap,h,True))
                                and (inner is not None)==least(*boxes(smaller,r,a,b,edge,-edge,h,False),*lattice(maps[:r],gap,h,False)),
                                "independent refined lattice propagation")
                        out["attempts"].append({"grid_m":token,"relaxed_admitted":relaxed is not None,"inner_admitted":inner is not None})
                        if relaxed is None or inner is not None:
                            out.update(status="exact_lattice_certificate",minimum_count=smaller if inner is not None else larger,
                                       witness_centres_m=[x*h for x in inner] if inner is not None else None)
                            break
                route=out.get("witness_centres_m")
                if route is not None:
                    require(len(route)==smaller and a<=route[0] and route[-1]<=b
                            and route[r-1]<=edge and route[-r]>=-edge
                            and all(y-x>=gap for x,y in pairwise(route))
                            and all(all(y<=m*x+c for m,c in group)
                                    for t,group in enumerate(maps[:r],1) for x,y in zip(route,route[t:])),
                            "new witness satisfies every original inequality")
                results.append(out)
    require(len(results)==extension["unresolved_count_intervals"],"complete refinement roster")
    value=marker|{"refinements":results}
    if saved is not None:
        require(serialized(saved)==serialized(value),"same complete amended proof")
        return {"status":"PASS","refinements_checked":len(results),
                "exact_continuous":sum(x["status"]=="exact_continuous" for x in results),
                "exact_lattice_certificates":sum(x["status"]=="exact_lattice_certificate" for x in results),
                "still_unresolved":sum(x["status"]=="unresolved" for x in results)}
    return value


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--producer-root",type=Path,default=ROOT/"drone-coordination")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args=cli.parse_args()
    context=bind(args.producer_root)
    method=context[-1]
    if args.action=="seal":
        require(not OUT.exists(),"fresh refined count study")
        claim(FREEZE,method)
        print(sha(FREEZE))
        return
    require(read(FREEZE)==method and sha(FREEZE)==args.freeze_sha256,"pinned refined count freeze")
    marker={"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,result=OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        require(read(first)==marker and sha(result)==args.study_sha256,"pinned first refined outcome")
    if args.action=="audit":
        result_value=compute(context,marker,read(result))
        sys.stdout.buffer.write(serialized(result_value|{"study_sha256":args.study_sha256}))
        return
    value=compute(context,marker)
    if args.action=="capture":
        claim(result,value)
    else:
        require(result.read_bytes()==serialized(value),"byte-identical refined replay")
    print(sha(result))


if __name__=="__main__":
    main()
