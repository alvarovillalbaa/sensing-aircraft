"""Exact affine envelopes and two nested position lattices."""

from collections import deque
from fractions import Fraction as Q
from itertools import pairwise
from math import ceil, floor, lcm

from run_shared import require, terrain, translated_lines


def lower_hull(lines):
    """Return switches in the minimum of affine lines, in position order."""
    parallel = {}
    for m,c in lines:
        parallel[m] = min(c,parallel.get(m,c))
    hull = []
    for m,c in sorted(parallel.items(),reverse=True):
        while hull:
            left,(prev,offset) = hull[-1]
            switch = (c-offset)/(prev-m)
            if left is None or switch>left:
                break
            hull.pop()
        hull.append((switch if hull else None,(m,c)))
    return hull


def support(native,radius,e,delta):
    candidates = translated_lines(native,radius,e,e-delta/2)
    span = (-radius+e,radius-e)
    cuts = sorted({x for interval,_,_ in candidates for x in interval})
    require(len(cuts)>=2 and (cuts[0],cuts[-1])==span,"complete support intervals")
    pieces = []
    for lo,hi in pairwise(cuts):
        mid = (lo+hi)/2
        hull = lower_hull(line for (a,b),line,_ in candidates if a<=mid<=b)
        require(hull,"uncovered support interval")
        for i,(start,line) in enumerate(hull):
            begin = lo if start is None else max(lo,start)
            end = min(hi,hull[i+1][0]) if i+1<len(hull) else hi
            if begin<end:
                if pieces and pieces[-1][2:]==line and begin==pieces[-1][1]:
                    pieces[-1] = (pieces[-1][0],end,*line)
                else:
                    pieces.append((begin,end,*line))
    require(pieces[0][0]==span[0] and pieces[-1][1]==span[1]
            and all(b==d and m>=n and m*b+c==n*d+f for (_,b,m,c),(d,_,n,f) in pairwise(pieces))
            and all(m>0 for _,_,m,_ in pieces),"verified concave monotone envelope")
    require(all(min(m*x+c for _,_,m,c in pieces)==terrain.minimum(candidates,x)[0] for x in cuts),
            "exact endpoint values")
    lines = {(m,c) for _,_,m,c in pieces}
    both = sorted(lines | {(1/m,c/m) for m,c in lines})
    return pieces,both


def edge_obstruction(a,b,left,step,lines,r):
    if a+(r-1)*step>left:
        return "edge_span_excluded"
    lo,hi = a,min(left-(r-1)*step,b-r*step)
    for m,c in lines:
        if m<1:
            hi=min(hi,(c-r*step)/(1-m))
        elif m>1:
            lo=max(lo,(c-r*step)/(1-m))
        elif c<r*step:
            return "first_loss_span_excluded"
    return "first_loss_span_excluded" if lo>hi else None


def lattice(lines,step,h,relaxed):
    bounds = []
    for group in lines:
        compiled = []
        for m,c in group:
            offset = c/h+(m if relaxed else 0)
            scale = lcm(m.denominator,offset.denominator)
            compiled.append((int(m*scale),int(offset*scale),scale))
        bounds.append(compiled)
    gap = ceil(step/h)-(1 if relaxed else 0)
    return bounds,gap


def boxes(n,r,a,b,left,right,h,relaxed):
    lo = floor if relaxed else ceil
    lows = [lo((right if i>=n-r else a)/h) for i in range(n)]
    highs = [floor((left if i<r else b)/h) for i in range(n)]
    return lows,highs


def greatest(lows,highs,maps,gap):
    """Propagate necessary upper bounds to a finite greatest solution."""
    n = len(lows)
    high = highs[:]
    changed = deque(range(n))
    queued = set(changed)
    if any(a>b for a,b in zip(lows,high)):
        return None

    def tighten(i,value):
        if value < high[i]:
            high[i] = value
            if i not in queued:
                queued.add(i)
                changed.append(i)
        return high[i]>=lows[i]

    while changed:
        i = changed.popleft()
        queued.remove(i)
        source = high[i]
        if i and not tighten(i-1,source-gap):
            return None
        for t,terms in enumerate(maps,1):
            j = i+t
            if j<n and not tighten(j,min((m*source+b)//d for m,b,d in terms)):
                return None
    return high
