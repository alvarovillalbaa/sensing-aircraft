"""Directed continuous moment bounds with dyadic mean-value certificates."""

from decimal import Context,Decimal as D,ROUND_FLOOR,ROUND_CEILING
from fractions import Fraction as F
from math import comb,isqrt
from functools import lru_cache

LOW=Context(prec=60,rounding=ROUND_FLOOR);HIGH=Context(prec=60,rounding=ROUND_CEILING)
ZERO=(D(0),D(0));ONE=(D(1),D(1))


def q(value):
    value=F(value);return LOW.divide(D(value.numerator),D(value.denominator)),HIGH.divide(D(value.numerator),D(value.denominator))
def add(a,b):return LOW.add(a[0],b[0]),HIGH.add(a[1],b[1])
def neg(a):return a[1].copy_negate(),a[0].copy_negate()
def sub(a,b):return add(a,neg(b))
def mul(a,b):return min(LOW.multiply(x,y) for x in a for y in b),max(HIGH.multiply(x,y) for x in a for y in b)
def div(a,b):
    if b[0]<=0:raise ValueError('positive interval divisor required')
    return mul(a,(LOW.divide(D(1),b[1]),HIGH.divide(D(1),b[0])))
def intersect(a,b):
    lo,hi=max(a[0],b[0]),min(a[1],b[1])
    if lo>hi:raise ValueError('empty enclosure intersection')
    return lo,hi
def square(a):return (D(0) if a[0]<=0<=a[1] else min(LOW.multiply(v,v) for v in a),max(HIGH.multiply(v,v) for v in a))
def magnitude(a):return D(0) if a[0]<=0<=a[1] else min(v.copy_abs() for v in a),max(v.copy_abs() for v in a)
def root(a):
    def bound(x):
        if x<0:raise ValueError('nonnegative square root required')
        v=F(x);scale=10**60;k=isqrt(v.numerator*scale*scale//v.denominator)
        return D(f'{k}e-60'),D(f'{k if F(k,scale)**2==v else k+1}e-60')
    return bound(a[0])[0],bound(a[1])[1]


@lru_cache(maxsize=32768)
def trig_point(x):
    if x.copy_abs()>D('1.25'):raise ValueError('proved monotone trigonometric domain exceeded')
    if x==0:return ZERO,ONE
    negative=x<0;x=x.copy_abs();v=(x,x);v2=mul(v,v);sine=term_s=v;cosine=term_c=ONE
    for j in range(1,25):
        term_s=neg(div(mul(term_s,v2),q((2*j)*(2*j+1))));sine=add(sine,term_s)
        term_c=neg(div(mul(term_c,v2),q((2*j-1)*(2*j))));cosine=add(cosine,term_c)
    rs=magnitude(div(mul(term_s,v2),q(50*51)))[1];rc=magnitude(div(mul(term_c,v2),q(49*50)))[1]
    sine=add(sine,(rs.copy_negate(),rs));cosine=add(cosine,(rc.copy_negate(),rc))
    return neg(sine) if negative else sine,cosine
def trig(a):
    left=trig_point(a[0]);right=trig_point(a[1]);sn=(left[0][0],right[0][1]);cs=(min(left[1][0],right[1][0]),D(1) if a[0]<=0<=a[1] else max(left[1][1],right[1][1]))
    if cs[0]<=0:raise ValueError('positive cosine not certified')
    return sn,cs


def polynomial(coefficients,u):return sum((F(a)*u**j for j,a in enumerate(coefficients)),F(0))
def bernstein(coefficients,lo,hi):
    degree=len(coefficients)-1;width=hi-lo
    power=[width**j*sum((F(coefficients[k])*comb(k,j)*lo**(k-j) for k in range(j,degree+1)),F(0)) for j in range(degree+1)]
    control=[sum((power[j]*F(comb(k,j),comb(degree,j)) for j in range(k+1)),F(0)) for k in range(degree+1)]
    return q(min(control))[0],q(max(control))[1]
def shape(lo,hi):
    h=lambda u:polynomial((0,0,0,10,-15,6),u)
    rate=lambda u:30*u*u*(1-u)**2
    values=[rate(lo),rate(hi)]+([F(15,8)] if lo<=F(1,2)<=hi else [])
    return (q(h(lo))[0],q(h(hi))[1]),(q(min(values))[0],q(max(values))[1]),bernstein((0,60,-180,120),lo,hi),bernstein((60,-360,360),lo,hi)


def dual(value,derivative=ZERO):return value,derivative
def da(a,b):return add(a[0],b[0]),add(a[1],b[1])
def dn(a):return neg(a[0]),neg(a[1])
def ds(a,b):return da(a,dn(b))
def dm(a,b):return mul(a[0],b[0]),add(mul(a[1],b[0]),mul(a[0],b[1]))
def dd(a,b):return div(a[0],b[0]),div(sub(mul(a[1],b[0]),mul(a[0],b[1])),square(b[0]))


def evaluate(parameters,lo,hi):
    if not 0<=lo<=hi<=1:raise ValueError('normalized phase domain required')
    a,b,duration,speed,gravity,*principal=map(F,parameters);ix,iy,iz=map(lambda v:dual(q(v)),principal)
    if min(duration,speed,gravity,*principal)<=0 or max(abs(a),abs(b))>F(5,4):raise ValueError('positive executed coefficients and bounded bank required')
    h,r,acc,jerk=shape(lo,hi);delta=q(b-a);dur=q(duration)
    bank=dual(add(q(a),mul(delta,h)),mul(delta,r));rate=dual(div(mul(delta,r),dur),div(mul(delta,acc),dur));acceleration=dual(div(mul(delta,acc),square(dur)),div(mul(delta,jerk),square(dur)))
    sn,cs=trig(bank[0]);s=dual(sn,mul(cs,bank[1]));c=dual(cs,neg(mul(sn,bank[1])));k=dual(div(q(gravity),q(speed)))
    s2=dm(s,s);c2=dm(c,c)
    mx=dn(da(dm(ix,acceleration),dd(dm(dm(ds(iz,iy),dm(k,k)),dm(s2,s)),c)))
    my=dn(dm(dm(dm(k,rate),s),da(ds(da(ix,iy),iz),dd(iy,c2))))
    mz=dm(dm(k,rate),da(dm(iz,c),dd(dm(ds(iy,ix),s2),c)))
    values=[mx,my,mz];squared=ZERO;derivative=ZERO
    for value,slope in values:squared=add(squared,square(value));derivative=add(derivative,mul(q(2),mul(value,slope)))
    return values,(squared,derivative)


def cell(parameters,depth,index):
    lo,hi=F(index,2**depth),F(index+1,2**depth);mid=(lo+hi)/2
    values,norm=evaluate(parameters,lo,hi);point,point_norm=evaluate(parameters,mid,mid);offset=q((hi-lo)/2);symmetric=(offset[1].copy_negate(),offset[1])
    enclosed=[intersect(v,add(p,mul(slope,symmetric))) for (v,slope),(p,_) in zip(values,point)]
    squared=intersect(norm[0],add(point_norm[0],mul(norm[1],symmetric)));squared=(max(D(0),squared[0]),squared[1])
    bounds=[magnitude(v) for v in enclosed]+[root(squared)]
    point_bounds=[magnitude(v) for v,_ in point]+[root(point_norm[0])]
    return {'depth':depth,'index':index,'upper':[v[1] for v in bounds],'point_lower':[v[0] for v in point_bounds],'u':mid}


def solve(parameters,settings,seed_u=()):
    root_cell=cell(parameters,0,0);leaves=[root_cell];lower=[D(0)]*4;witness=[F(0)]*4;calls=1
    def update(values,u):
        for j,value in enumerate(values):
            if value>lower[j]:lower[j]=value;witness[j]=u
    guides={F(0),F(1,2),F(1)} if F(parameters[0])==F(parameters[1]) else {F(j,settings['guide_subintervals']) for j in range(settings['guide_subintervals']+1)}
    for u in sorted(guides|set(map(F,seed_u))):
        if not 0<=u<=1:raise ValueError('source witness outside phase')
        points,norm=evaluate(parameters,u,u);update([magnitude(v)[0] for v,_ in points]+[root(norm[0])[0]],u)
    update(root_cell['point_lower'],root_cell['u'])
    while True:
        upper=[max(c['upper'][j] for c in leaves) for j in range(4)]
        tolerances=[max(D(settings['absolute_width_Nm']),LOW.multiply(D(settings['relative_width']),v)) for v in lower]
        resolved=all(HIGH.subtract(b,a)<=t for a,b,t in zip(lower,upper,tolerances))
        if resolved or len(leaves)>=settings['maximum_leaves'] or max(c['depth'] for c in leaves)>=settings['maximum_depth']:break
        chosen=max(range(len(leaves)),key=lambda n:(max(HIGH.divide(max(D(0),HIGH.subtract(leaves[n]['upper'][j],lower[j])),tolerances[j]) for j in range(4)),-leaves[n]['depth'],-leaves[n]['index']))
        old=leaves.pop(chosen)
        for index in (old['index']*2,old['index']*2+1):
            new=cell(parameters,old['depth']+1,index);calls+=1;leaves.append(new);update(new['point_lower'],new['u'])
    ordered=sorted(leaves,key=lambda c:F(c['index'],2**c['depth']))
    return {'peak_bounds':[[str(a),str(b)] for a,b in zip(lower,upper)],'witness_u':[str(u) for u in witness],
            'leaves':[[c['depth'],c['index']] for c in ordered],'bound_cell_evaluations':calls,'width_diagnostic':'RESOLVED' if resolved else 'UNRESOLVED',
            'guide_is_proof':False,'guarantee':'Whole-phase net-moment requirements in the exact executed-coefficient extension only;no actuator allocation.'}
