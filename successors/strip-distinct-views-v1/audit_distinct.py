"""Verify exact piecewise geometry and audit count exclusions from below."""

from bisect import bisect_left,bisect_right
from collections import Counter, deque
from fractions import Fraction as Q
from functools import cache
from itertools import combinations,pairwise
from math import floor

from audit_shared import pair_limit
from run_shared import require,terrain,translated_lines
from placement import boxes,lattice
from run_distinct import totals


def least(lows,highs,maps,gap):
    n = len(lows)
    if any(a>b for a,b in zip(lows,highs)):
        return False
    low = lows[:]
    changed = deque(range(n-1,-1,-1))
    pending = set(changed)

    def raise_to(i,target):
        if target>highs[i]:
            return False
        if target>low[i]:
            low[i]=target
            if i not in pending:
                pending.add(i)
                changed.append(i)
        return True

    while changed:
        j=changed.popleft()
        pending.remove(j)
        end=low[j]
        for t,terms in enumerate(maps,1):
            i=j-t
            if i>=0:
                needed=max(-((b-d*end)//m) for m,b,d in terms)
                if not raise_to(i,needed):
                    return False
        if j+1<n and not raise_to(j+1,end+gap):
            return False
    return True


def support_proof(written,native,radius,e,d,q,cap,grade,polygon):
    pieces=[tuple(map(Q,line)) for line in written]
    a,b=-radius+e,radius-e
    require(pieces[0][0]==a and pieces[-1][1]==b
            and all(a<b and m>0 for a,b,m,_ in pieces)
            and all(y==z and m>=n and m*y+c==n*z+f for (_,y,m,c),(z,_,n,f) in pairwise(pieces)),
            "piecewise affine, increasing and concave")
    raw=translated_lines(native,radius,e,e-d/2)
    base_knots=sorted({x for ab,_,_ in native for x in ab})
    knots=sorted({x for ab,_,_ in raw for x in ab} | {x for p in pieces for x in p[:2]})
    declared={(m,c) for _,_,m,c in pieces}
    for x in knots:
        l,r=x-e,x+e-d
        interior=base_knots[bisect_right(base_knots,l):bisect_left(base_knots,r)]
        actual=min(polygon(t,q,cap,grade)+x-t-d for t in (l,*interior,r))
        require(actual==min(m*x+c for m,c in declared),"pattern agrees with independent terrain polygons")
    for lo,hi in pairwise(knots):
        x=(lo+hi)/2
        want=next((m,c) for a,b,m,c in pieces if a<=x<=b)
        require(any(line==want and a<=lo<=hi<=b for (a,b),line,_ in raw),
                "attaining literal affine segment across each subinterval")
    return sorted(declared|{(1/m,c/m) for m,c in declared}),len(knots)


def closure(a,b,edge,gap,maps,r):
    end=min(edge-(r-1)*gap,b-r*gap)
    if a+(r-1)*gap>edge:
        return "edge_span_excluded"
    if end<a:
        return "first_loss_span_excluded"
    # A concave piecewise-linear gap reaches its maximum at an endpoint or switch.
    lines=[(m-1,c) for m,c in maps[-1]]
    candidates={a,end}
    for (m,c),(n,f) in combinations(lines,2):
        if m!=n:
            x=(f-c)/(m-n)
            if a<x<end:
                candidates.add(x)
    widest=max(min(m*x+c for m,c in lines) for x in candidates)
    return "first_loss_span_excluded" if widest<r*gap else None


def audit(plan,context,old,marker,saved):
    require(all(saved[k]==v for k,v in marker.items()),"same study and source")
    optics,layouts,sensors,_,earlier,cards,_=context
    slope=Q(plan["primary_slope"])
    card,frac=plan["position_card"],plan["drift_fraction"]
    e=cards[card]
    d=2*e*Q(frac)
    grid=Q(plan["position_grid_m"])
    roll=Q(optics["roll_tangent_abs"])
    stats=Counter()
    polygon=cache(pair_limit)
    get_lines=cache(terrain.candidate_lines)
    for ref,previous,row in zip(earlier["rows"],old["rows"],saved["rows"],strict=True):
        require(all(ref[k]==previous[k]==row[k] for k in ("world_id","family","sensor")),"same layout-camera roster")
        width,height,q=layouts[row["world_id"],row["family"]]
        lens=sensors[row["sensor"]]
        ray=(lens-roll)/(1+lens*roll)
        radius=width/2
        cap,grade=ray*height,ray*slope
        a,b=-radius+e,radius-e
        edge=-radius+ray*(height-slope*radius)-e
        native=get_lines(q,cap,grade,(-radius,radius))
        maps=[]
        for t,pieces in zip(range(1,max(plan["loss_counts"])+2),row["affine_pieces_by_gap"],strict=True):
            group,count=support_proof(pieces,native,radius,e,min(t*d,2*e),q,cap,grade,polygon)
            maps.append(group)
            stats["envelope_points_checked"]+=count
        require(set(row["baseline_ratios"])==set(plan["minimum_baseline_to_height"]),"complete baseline analysis")
        for baseline,by_loss in row["baseline_ratios"].items():
            exact=height*Q(baseline)
            gap=exact+d
            outer=1+floor((b-a)/gap)
            require(set(by_loss)==set(map(str,plan["loss_counts"])),"complete loss analysis")
            for loss,answer in by_loss.items():
                r=int(loss)+1
                previous_n=previous["conditions"][str(slope)][card]["plans"][frac][loss]["minimum_passes"]
                require(answer["inherited_minimum"]==previous_n and Q(answer["required_actual_baseline_m"])==exact
                        and answer["count_ceiling"]==outer,"source lower count and total span ceiling")
                state=closure(a,b,edge,gap,maps[:r],r) or ("total_span_excluded" if previous_n>outer else None)
                stats["baseline_roles"]+=1
                if state:
                    require(answer["status"]==state and "relaxed_count_attempts" not in answer,
                            "continuous obstruction matches")
                    stats["continuous_obstructions_checked"]+=1
                    continue
                relaxed=lattice(maps[:r],gap,grid,True)
                attempts=answer["relaxed_count_attempts"]
                upper=answer.get("sufficient_count")
                require([n for n,_ in attempts]==list(range(previous_n,(upper or outer)+1)),"all counts retained")
                lower=None
                for n,admitted in attempts:
                    actual=least(*boxes(n,r,a,b,edge,-edge,grid,True),*relaxed)
                    require(admitted==actual,"independent finite lower propagation")
                    if admitted and lower is None:
                        lower=n
                    stats["relaxed_counts_checked"]+=1
                require(answer.get("lower_count")==lower,"first relaxation admitted")
                if upper is None:
                    require(answer["status"]==("unresolved" if lower else "all_counts_excluded"),"complete disposition")
                    continue
                require(answer["status"]==("exact_minimum" if upper==lower else "bounded_minimum"),"correct count bracket")
                centers=list(map(Q,answer["witness_centres_m"]))
                require(len(centers)==upper and a<=centers[0]<=centers[-1]<=b
                        and centers[r-1]<=edge and centers[-r]>=-edge
                        and all(y-x>=gap for x,y in pairwise(centers))
                        and all((x/grid).denominator==1 for x in centers),"exact edge and distinct-separation witness")
                for t,group in enumerate(maps[:r],1):
                    for x,y in zip(centers,centers[t:]):
                        require(all(y<=m*x+c for m,c in group),"all surviving-pair overlap inequalities")
                        stats["witness_pairs_checked"]+=1
                stats["witnesses_checked"]+=1
    require(saved["summary"]==totals(saved["rows"],plan),"same joined counts")
    return {"status":"PASS",**stats,"independent_terrain_polygons":polygon.cache_info().misses}
