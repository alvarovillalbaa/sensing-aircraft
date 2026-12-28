"""Closed adjacent-lane connector with bounded bank rate; no flight control."""
import math

NODES=(.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363)
WEIGHTS=(.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763)
PARAMETER_KEYS={'mass_kg','gravity_m_s2','density_kg_m3','area_m2','aspect_ratio','oswald','cd0','eta',
                'auxiliary_W','max_power_W','cl_max','stall_margin','max_load_factor','radius_m','speed_min_m_s','speed_max_m_s'}


def valid(value, name, positive=True):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError('finite numeric '+name+' required')
    if (positive and value<1e-12) or abs(value)>1e6:raise ValueError('unsupported '+name)
    return value


def log_cos(phi):
    return -.5*math.log1p(math.tan(phi)**2)


def heading_change(segment,t,speed,gravity):
    p,q=segment['bank_start_rad'],segment['roll_rate_rad_s']
    if q==0:return gravity*math.tan(p)*t/speed
    return gravity*(log_cos(p)-log_cos(p+q*t))/(speed*q)


def gauss(fn,duration,panels):
    values=[]
    for i in range(panels):
        mid=duration*(i+.5)/panels;half=duration/(2*panels)
        for x,w in zip(NODES,WEIGHTS):
            values.extend((half*w*fn(mid-half*x),half*w*fn(mid+half*x)))
    return math.fsum(values)


def advance(segment,pose,speed,gravity,panels):
    x,y,psi=pose;t=segment['duration_s'];q=segment['roll_rate_rad_s'];bank=segment['bank_start_rad']
    delta=heading_change(segment,t,speed,gravity)
    if q==0:
        omega=gravity*math.tan(bank)/speed
        if omega==0:dx,dy=speed*t*math.cos(psi),speed*t*math.sin(psi)
        else:dx,dy=speed*(math.sin(psi+delta)-math.sin(psi))/omega,speed*(math.cos(psi)-math.cos(psi+delta))/omega
    else:
        dx=speed*gauss(lambda z:math.cos(psi+heading_change(segment,z,speed,gravity)),t,panels)
        dy=speed*gauss(lambda z:math.sin(psi+heading_change(segment,z,speed,gravity)),t,panels)
    return [x+dx,y+dy,psi+delta]


def turn_profile(angle,sign,speed,gravity,bank_cap,roll_cap,label):
    if angle==0:return []
    # Stable form of acos(exp(-angle*V*q/(2g))) for triangular bank profiles.
    threshold=-2*gravity*log_cos(bank_cap)/(speed*roll_cap)
    peak=bank_cap if angle>=threshold else math.atan(math.sqrt(math.expm1(angle*speed*roll_cap/gravity)))
    ramp=peak/roll_cap
    ramps_heading=-2*gravity*log_cos(peak)/(speed*roll_cap)
    hold=0. if angle<threshold else max(0.,(angle-ramps_heading)/(gravity*math.tan(peak)/speed))
    records=[{'duration_s':ramp,'bank_start_rad':0.,'roll_rate_rad_s':sign*roll_cap,'label':label+'-in'}]
    if hold>0:records.append({'duration_s':hold,'bank_start_rad':sign*peak,'roll_rate_rad_s':0.,'label':label+'-hold'})
    records.append({'duration_s':ramp,'bank_start_rad':sign*peak,'roll_rate_rad_s':-sign*roll_cap,'label':label+'-out'})
    return records


def schedule(alpha,straight,speed,gravity,bank_cap,roll_cap):
    result=[]
    for angle,sign,label in [(alpha,-1,'right1'),(math.pi/2+alpha,1,'left1')]:
        result.extend(turn_profile(angle,sign,speed,gravity,bank_cap,roll_cap,label))
    if straight>0:result.append({'duration_s':straight/speed,'bank_start_rad':0.,'roll_rate_rad_s':0.,'label':'cross-track-straight'})
    for angle,sign,label in [(math.pi/2+alpha,1,'left2'),(alpha,-1,'right2')]:
        result.extend(turn_profile(angle,sign,speed,gravity,bank_cap,roll_cap,label))
    return result


def endpoint(segments,speed,gravity,panels):
    pose=[0.,0.,0.]
    for segment in segments:pose=advance(segment,pose,speed,gravity,panels)
    return pose


def build(parameters,speed,spacing,roll_cap=.3):
    if not isinstance(parameters,dict) or set(parameters)!=PARAMETER_KEYS:
        raise ValueError('exact SI parameter fields required')
    if any(isinstance(v,bool) or not isinstance(v,(str,int,float)) or len(str(v))>128 for v in parameters.values()):
        raise ValueError('bounded numeric parameters required')
    p={k:float(v) for k,v in parameters.items()}
    for k,v in p.items():valid(v,k,positive=k!='auxiliary_W')
    if p['auxiliary_W']<0 or not (0<p['eta']<=1 and 0<p['oswald']<=1 and p['stall_margin']>=1 and p['max_load_factor']>1):
        raise ValueError('unsupported power, efficiency or margin')
    speed=valid(speed,'airspeed');spacing=valid(spacing,'lane spacing');roll_cap=valid(roll_cap,'bank rate')
    if not .01<=roll_cap<=1 or not p['speed_min_m_s']<=speed<=p['speed_max_m_s']:
        raise ValueError('unsupported bank rate or airspeed')
    g=p['gravity_m_s2'];bank_cap=math.atan(speed*speed/(g*p['radius_m']))
    if bank_cap>=1.2:raise ValueError('bank angle outside implementation domain')
    def shaped(a,straight=0):return schedule(a,straight,speed,g,bank_cap,roll_cap)
    base=endpoint(shaped(0.),speed,g,4)[1]
    if spacing>=base:alpha=0.;straight=spacing-base;kind='two-left-turns-with-straight'
    else:
        lo,hi=0.,math.pi
        high=endpoint(shaped(hi),speed,g,4)[1]
        if not high<=spacing<=base:
            return {'status':'family_unresolved','reason':'no_registered_alpha_bracket','base_spacing_m':base,'high_alpha_spacing_m':high,'target_spacing_m':spacing}
        for _ in range(52):
            mid=(lo+hi)/2
            if endpoint(shaped(mid),speed,g,4)[1]>spacing:lo=mid
            else:hi=mid
        alpha=(lo+hi)/2;straight=0.;kind='right-left-left-right-loop'
    segments=shaped(alpha,straight);primary=endpoint(segments,speed,g,4);refined=endpoint(segments,speed,g,8)
    qs=p['density_kg_m3']*speed*speed*p['area_m2']/2
    p0=qs*p['cd0']*speed/p['eta']+p['auxiliary_W']
    pi=(p['mass_kg']*g)**2*speed/(qs*math.pi*p['oswald']*p['aspect_ratio']*p['eta'])
    duration=math.fsum(x['duration_s'] for x in segments);integrals=[];peak_bank=0.
    for s in segments:
        a,q,t=s['bank_start_rad'],s['roll_rate_rad_s'],s['duration_s'];b=a+q*t
        peak_bank=max(peak_bank,abs(a),abs(b))
        integral=t/(math.cos(a)**2) if q==0 else (math.tan(b)-math.tan(a))/q
        integrals.append(p0*t+pi*integral)
    peak_load=1/math.cos(peak_bank);peak_cl=peak_load*p['mass_kg']*g/qs
    peak_power=p0+pi/(math.cos(peak_bank)**2)
    closure=math.hypot(refined[0],refined[1]-spacing);heading_error=abs(refined[2]-math.pi)
    numerical=math.hypot(primary[0]-refined[0],primary[1]-refined[1])
    supported=(closure<=1e-7 and heading_error<=1e-10 and numerical<=1e-7
               and peak_load<=p['max_load_factor'] and peak_cl<=p['cl_max']/p['stall_margin']**2
               and peak_power<=p['max_power_W'])
    return {'schema_id':'ae01/banked-connector/1.0.0','status':'model_supported' if supported else 'retained_gate_failure',
        'family':kind,'alpha_rad':alpha,'middle_straight_m':straight,'airspeed_m_s':speed,
        'target_spacing_m':spacing,'roll_cap_rad_s':roll_cap,'bank_cap_rad':bank_cap,
        'segments':segments,'duration_s':duration,'length_m':speed*duration,
        'energy_Wh':math.fsum(integrals)/3600,'peak_load_factor':peak_load,'peak_cl':peak_cl,'peak_bus_power_W':peak_power,
        'endpoint_primary':primary,'endpoint_refined':refined,'position_closure_m':closure,
        'heading_closure_rad':heading_error,'primary_refinement_m':numerical,
        'legacy_length_proxy_m':math.pi*p['radius_m']+spacing,
        'physical_validation':False,'control_authority':'none'}
