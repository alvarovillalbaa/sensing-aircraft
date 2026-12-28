"""Separate Decimal80 interval reconstruction and full-Euler point controls."""

from decimal import Context,Decimal as D,ROUND_FLOOR,ROUND_CEILING,ROUND_HALF_EVEN
from fractions import Fraction as F
from math import factorial
from functools import lru_cache

DOWN=Context(prec=80,rounding=ROUND_FLOOR);UP=Context(prec=80,rounding=ROUND_CEILING);NEAR=Context(prec=80,rounding=ROUND_HALF_EVEN)
Z=(D(0),D(0));O=(D(1),D(1))
def q(value):
    v=F(value);return DOWN.divide(D(v.numerator),D(v.denominator)),UP.divide(D(v.numerator),D(v.denominator))
def add(a,b):return DOWN.add(a[0],b[0]),UP.add(a[1],b[1])
def neg(a):return a[1].copy_negate(),a[0].copy_negate()
def sub(a,b):return add(a,neg(b))
def mul(a,b):return min(DOWN.multiply(x,y) for x in a for y in b),max(UP.multiply(x,y) for x in a for y in b)
def div(a,b):
    if b[0]<=0:raise ValueError('reference positive divisor')
    return mul(a,(DOWN.divide(D(1),b[1]),UP.divide(D(1),b[0])))
def square(a):return (D(0) if a[0]<=0<=a[1] else min(DOWN.multiply(x,x) for x in a),max(UP.multiply(x,x) for x in a))
def absolute(a):return D(0) if a[0]<=0<=a[1] else min(x.copy_abs() for x in a),max(x.copy_abs() for x in a)
def meet(a,b):
    lo,hi=max(a[0],b[0]),min(a[1],b[1])
    if lo>hi:raise ValueError('reference empty intersection')
    return lo,hi
def root(a):
    lo=NEAR.sqrt(a[0]);hi=NEAR.sqrt(a[1])
    for _ in range(4):
        if F(lo)**2<=F(a[0]):break
        lo=NEAR.next_minus(lo)
    for _ in range(4):
        if F(hi)**2>=F(a[1]):break
        hi=NEAR.next_plus(hi)
    if F(lo)**2>F(a[0]) or F(hi)**2<F(a[1]):raise ValueError('reference root bracket failed')
    return lo,hi


@lru_cache(maxsize=32768)
def trig_point(x):
    if x.copy_abs()>D('1.25'):raise ValueError('reference trigonometric domain')
    if not x:return Z,O
    negative=x<0;v=(x.copy_abs(),x.copy_abs());power=O;s=c=Z;v2=mul(v,v)
    for j in range(33):
        ts=div(mul(power,v),q(factorial(2*j+1)));tc=div(power,q(factorial(2*j)))
        s=add(s,neg(ts) if j%2 else ts);c=add(c,neg(tc) if j%2 else tc);power=mul(power,v2)
    rs=div(mul(power,v),q(factorial(67)))[1];rc=div(power,q(factorial(66)))[1]
    s=add(s,(rs.copy_negate(),rs));c=add(c,(rc.copy_negate(),rc))
    return neg(s) if negative else s,c
def trig(a):
    left=trig_point(a[0]);right=trig_point(a[1])
    return (left[0][0],right[0][1]),(min(left[1][0],right[1][0]),D(1) if a[0]<=0<=a[1] else max(left[1][1],right[1][1]))
def shape(lo,hi):
    h=lambda x:10*x**3-15*x**4+6*x**5
    rate=lambda x:30*x*x*(1-x)**2
    acc=lambda x:60*x-180*x*x+120*x**3
    jerk=lambda x:60-360*x+360*x*x
    width=hi-lo;controls=[acc(lo),acc(lo)+width*jerk(lo)/3,acc(hi)-width*jerk(hi)/3,acc(hi)]
    rates=[rate(lo),rate(hi)]+([F(15,8)] if lo<=F(1,2)<=hi else [])
    jerks=[jerk(lo),jerk(hi)]+([F(-30)] if lo<=F(1,2)<=hi else [])
    # The primary uses a generic Bernstein power conversion for the quadratic jerk.
    # Its hull can be wider than the exact quadratic range used here.
    return (q(h(lo))[0],q(h(hi))[1]),(q(min(rates))[0],q(max(rates))[1]),(q(min(controls))[0],q(max(controls))[1]),(q(min(jerks))[0],q(max(jerks))[1])
def da(a,b):return add(a[0],b[0]),add(a[1],b[1])
def dn(a):return neg(a[0]),neg(a[1])
def ds(a,b):return da(a,dn(b))
def dm(a,b):return mul(a[0],b[0]),add(mul(a[1],b[0]),mul(a[0],b[1]))
def dd(a,b):return div(a[0],b[0]),div(sub(mul(a[1],b[0]),mul(a[0],b[1])),square(b[0]))
def evaluate(parameters,lo,hi):
    a,b,d,v,g,*inertia=map(F,parameters);h,r,ac,j=shape(lo,hi);delta=q(b-a);duration=q(d)
    bank=(add(q(a),mul(delta,h)),mul(delta,r));rate=(div(mul(delta,r),duration),div(mul(delta,ac),duration));acc=(div(mul(delta,ac),square(duration)),div(mul(delta,j),square(duration)))
    sn,cs=trig(bank[0]);s=(sn,mul(cs,bank[1]));c=(cs,neg(mul(sn,bank[1])));k=(div(q(g),q(v)),Z);ix,iy,iz=[(q(value),Z) for value in inertia]
    s2=dm(s,s);c2=dm(c,c)
    mx=dn(da(dm(ix,acc),dd(dm(dm(ds(iz,iy),dm(k,k)),dm(s2,s)),c)))
    my=dn(dm(dm(dm(k,rate),s),da(ds(da(ix,iy),iz),dd(iy,c2))))
    mz=dm(dm(k,rate),da(dm(iz,c),dd(dm(ds(iy,ix),s2),c)))
    values=[mx,my,mz];norm=derivative=Z
    for value,slope in values:norm=add(norm,square(value));derivative=add(derivative,mul(q(2),mul(value,slope)))
    return values,(norm,derivative)
def point(parameters,u):
    values,norm=evaluate(parameters,u,u);return [absolute(v) for v,_ in values]+[root(norm[0])]
def cell(parameters,depth,index):
    lo,hi=F(index,2**depth),F(index+1,2**depth);mid=(lo+hi)/2;values,norm=evaluate(parameters,lo,hi);pv,pn=evaluate(parameters,mid,mid);radius=q((hi-lo)/2)[1];offset=(radius.copy_negate(),radius)
    component=[meet(value,add(center,mul(slope,offset))) for (value,slope),(center,_) in zip(values,pv)]
    squared=meet(norm[0],add(pn[0],mul(norm[1],offset)));squared=(max(D(0),squared[0]),squared[1])
    return [absolute(v) for v in component]+[root(squared)]
def euler_point(parameters,u):
    a,b,d,v,g,*inertia=map(F,parameters);h,r,ac,_=shape(u,u);delta=q(b-a);bank=add(q(a),mul(delta,h));rate=div(mul(delta,r),q(d));acc=div(mul(delta,ac),square(q(d)));s,c=trig(bank)
    # Rz(heading)*Rx(-bank): derive omega/alpha first,then apply Euler's equation.
    p=neg(rate);w=div(mul(q(g),s),mul(q(v),c));wd=div(mul(q(g),rate),mul(q(v),square(c)))
    omega=[p,neg(mul(w,s)),mul(w,c)]
    alpha=[neg(acc),neg(add(mul(wd,s),mul(mul(w,rate),c))),sub(mul(wd,c),mul(mul(w,rate),s))]
    momentum=[mul(q(i),x) for i,x in zip(inertia,omega)]
    cross=[sub(mul(omega[1],momentum[2]),mul(omega[2],momentum[1])),sub(mul(omega[2],momentum[0]),mul(omega[0],momentum[2])),sub(mul(omega[0],momentum[1]),mul(omega[1],momentum[0]))]
    return [add(mul(q(i),value),gyroscopic) for i,value,gyroscopic in zip(inertia,alpha,cross)]
