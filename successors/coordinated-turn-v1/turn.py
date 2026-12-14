"""Steady level coordinated-turn envelope; authored polar, no flight authority."""

from decimal import Context, Decimal, localcontext, ROUND_HALF_EVEN, InvalidOperation, DivisionByZero, Overflow
from functools import wraps
import re

CTX = Context(prec=80, rounding=ROUND_HALF_EVEN, traps=[InvalidOperation, DivisionByZero, Overflow])
PI = Decimal('3.1415926535897932384626433832795028841971693993751058209749445923078164062862089986')
EPS = Decimal('1e-40')
KEYS = {'mass_kg', 'gravity_m_s2', 'density_kg_m3', 'area_m2', 'aspect_ratio', 'oswald',
        'cd0', 'eta', 'auxiliary_W', 'max_power_W', 'cl_max', 'stall_margin',
        'max_load_factor', 'radius_m', 'speed_min_m_s', 'speed_max_m_s'}


def fixed(fn):
    @wraps(fn)
    def call(*a, **kw):
        with localcontext(CTX):
            return fn(*a, **kw)
    return call


def number(s):
    if not isinstance(s, str) or len(s) > 100 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', s):
        raise ValueError('bounded decimal string required')
    x = Decimal(s)
    if not x.is_finite() or x < 0 or x > Decimal('1e8') or (x and x < Decimal('1e-12')):
        raise ValueError('unsupported numerical domain')
    return x


def parameters(record):
    if not isinstance(record, dict) or set(record) != KEYS:
        raise ValueError('exact SI parameter fields required')
    p = {k: number(v) for k, v in record.items()}
    if any(v <= 0 for k, v in p.items() if k != 'auxiliary_W'):
        raise ValueError('positive physical parameters required')
    if not (p['eta'] <= 1 and p['oswald'] <= 1 and p['stall_margin'] >= 1 and p['max_load_factor'] > 1
            and p['speed_min_m_s'] < p['speed_max_m_s'] <= 100):
        raise ValueError('unsupported efficiency, margin, load or speed domain')
    return p


def coefficients(p):
    m, g, rho, s = (p[k] for k in ('mass_kg','gravity_m_s2','density_kg_m3','area_m2'))
    k = 1 / (PI * p['oswald'] * p['aspect_ratio'])
    a = (rho*s*p['cd0']/2 + 2*k*m*m/(rho*s*p['radius_m']**2))/p['eta']
    b = 2*k*(m*g)**2/(rho*s*p['eta'])
    delta = (rho*s*p['cl_max']/(2*p['stall_margin']**2))**2 - (m/p['radius_m'])**2
    return a, b, delta


def power(v, a, b, auxiliary):
    return a*v**3+b/v+auxiliary


def text(x):
    return '0' if not x else str(x)


@fixed
def state(record, speed_m_s):
    p, v = parameters(record), number(speed_m_s)
    if not p['speed_min_m_s'] <= v <= p['speed_max_m_s']:
        raise ValueError('speed outside declared interval')
    m,g,rho,s,r = (p[k] for k in ('mass_kg','gravity_m_s2','density_kg_m3','area_m2','radius_m'))
    weight, q = m*g, rho*v*v/2
    tan_bank = v*v/(g*r)
    n = (1+tan_bank*tan_bank).sqrt()
    cl = n*weight/(q*s)
    parasite = q*s*p['cd0']
    induced = q*s*cl*cl/(PI*p['oswald']*p['aspect_ratio'])
    bus = (parasite+induced)*v/p['eta']+p['auxiliary_W']
    stall = (2*n*weight/(rho*s*p['cl_max'])).sqrt()
    straight = (parasite+induced/(n*n))*v/p['eta']
    failures = []
    if v < p['stall_margin']*stall: failures.append('turn_stall_margin')
    if n > p['max_load_factor']: failures.append('authored_load_factor')
    if bus > p['max_power_W']: failures.append('steady_bus_power')
    values = {'load_factor':n,'tan_bank':tan_bank,'lift_N':n*weight,'cl':cl,
        'parasite_drag_N':parasite,'induced_drag_N':induced,'bus_power_W':bus,
        'turn_stall_speed_m_s':stall,'straight_propulsion_W':straight,
        'old_15_percent_proxy_bus_W':Decimal('1.15')*straight+p['auxiliary_W']}
    return {'speed_m_s':speed_m_s,'values':{k:text(v) for k,v in values.items()},
        'status':'model_feasible' if not failures else 'model_infeasible','violations':failures}


def fourth(x):
    return x.sqrt().sqrt()


@fixed
def envelope(record):
    p = parameters(record)
    a,b,delta = coefficients(p)
    output = {'schema_id':'ae01/coordinated-turn-envelope/1.0.0',
        'power_coefficients':{'a_W_s3_m3':text(a),'b_W_m_s':text(b)},
        'stall_delta':text(delta),'supported_interval_m_s':None,
        'boundary_brackets_m_s':None,'status':'model_infeasible','reason':None,
        'physical_validation':False,'evidence_class':'synthetic_fixture','control_authority':'none'}
    if delta <= 0:
        output['reason']='stall_radius_impossible'; return output
    low4 = max(p['speed_min_m_s']**4, (p['mass_kg']*p['gravity_m_s2'])**2/delta)
    high4 = min(p['speed_max_m_s']**4, (p['gravity_m_s2']*p['radius_m'])**2*(p['max_load_factor']**2-1))
    if low4 > high4:
        output['reason']='stall_load_domain_disjoint'; return output
    lower, upper = fourth(low4), fourth(high4)
    best = min(upper, max(lower, fourth(b/(3*a))))
    minimum = power(best,a,b,p['auxiliary_W'])
    output.update(minimum_bus_power_W=text(minimum),minimum_power_speed_m_s=text(best))
    difference = minimum-p['max_power_W']
    if abs(difference) <= EPS or upper-lower <= 4*EPS:
        output.update(status='indeterminate',reason='numerical_tangency_or_degenerate_interval'); return output
    if difference > 0:
        output['reason']='power_insufficient'; return output
    lower_bracket, upper_bracket = [lower,lower], [upper,upper]
    if power(lower,a,b,p['auxiliary_W']) > p['max_power_W']:
        lo,hi = lower,best
        for _ in range(200):
            mid=(lo+hi)/2
            if power(mid,a,b,p['auxiliary_W']) > p['max_power_W']:lo=mid
            else:hi=mid
        lower_bracket=[lo,hi]; lower=hi
    if power(upper,a,b,p['auxiliary_W']) > p['max_power_W']:
        lo,hi = best,upper
        for _ in range(200):
            mid=(lo+hi)/2
            if power(mid,a,b,p['auxiliary_W']) <= p['max_power_W']:lo=mid
            else:hi=mid
        upper_bracket=[lo,hi]; upper=lo
    # A declared numerical inset makes the returned closed interval conservative.
    # It is not a physical margin or a calibrated uncertainty allowance.
    lower+=EPS;upper-=EPS
    if lower >= upper:
        output.update(status='indeterminate',reason='numerically_unresolved_interval'); return output
    output.update(status='model_feasible',reason='certified_inner_interval',
        supported_interval_m_s=[text(lower),text(upper)],
        boundary_brackets_m_s=[[text(pair[0]-EPS/100),text(pair[1]+EPS/100)]
                              for pair in (lower_bracket,upper_bracket)])
    return output
