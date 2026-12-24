"""Sealed supplementary generator: only the independent test namespace is enabled."""
import math
from fractions import Fraction
import numpy as np

PRODUCTION_NAMESPACE = "ami.m312.wrap.v1"
TEST_NAMESPACE = "ami.m312.test.v1"
TEST_SEED = 92117
BANDS = ((Fraction(0),Fraction(1,10)),(Fraction(1,10),Fraction(1)),(Fraction(1),Fraction(5)),(Fraction(5),Fraction(9)))

def unit_from_raw(word):
    """Exact open-uniform midpoint; binary64 rounding is deferred."""
    return Fraction(2*(int(word)>>12)+1, 1<<53)

def _group(index, namespace, seed, numeric_base):
    if (namespace,seed,numeric_base)!=(TEST_NAMESPACE,TEST_SEED,20_000_000): raise PermissionError("only test namespace is enabled")
    if np.__version__ != "2.3.5": raise RuntimeError("supplementary generator requires NumPy 2.3.5")
    if not 0 <= index < 544: raise ValueError("group index out of range")
    rng=np.random.PCG64(np.random.SeedSequence([seed,index]))
    draws=[unit_from_raw(x) for x in rng.random_raw(16)]
    panel=index>=512
    if panel:
        side=(index-512)%2; resolution=[128,256][((index-512)//2)%2]
        cls=None; band=None; separation=Fraction(10)
    else:
        stratum=index//16
        cls=stratum//16; band=(stratum//4)%4; side=(stratum//2)%2; resolution=[128,256][stratum%2]
        low,high=BANDS[band]
        distance=low+(high-low)*draws[0]
        separation=Fraction(10)+distance if cls else Fraction(10)-distance
    low=max(Fraction(0),separation-10); high=min(Fraction(10),separation)
    if not low < high: raise ValueError("empty phase domain")
    phase=low+(high-low)*draws[1]
    high_angle=360-(separation-phase)
    angles=[phase,high_angle] if side==0 else [high_angle,phase]
    if not (0<phase<10 and 350<=high_angle<360): raise ValueError("rational wrap validation failed")
    angles_rad=[float(a)*math.pi/180 for a in angles]
    if not (all(0 <= a < 2*math.pi for a in angles_rad) and min(angles_rad)<math.pi/18 and max(angles_rad)>=350*math.pi/180):
        raise ValueError("binary64 wrap validation failed")
    variable=[float(4+40*u) for u in draws[2:4]]
    if not all(4.0 < r < 44.0 for r in variable): raise ValueError("binary64 radius endpoint")
    variants=[]
    for radius_mode in ("fixed","variable"):
        radii=[32.0,32.0] if radius_mode=="fixed" else variable.copy()
        for variant in range(4):
            invalid=variant==3 and index%16==0
            rr=radii.copy()
            if invalid: rr[1]=0.0
            bound=[0.0,0.125,0.0625,0.125][variant]
            if variant==0: noise=[[0.0,0.0],[0.0,0.0]]
            else:
                vals=draws[4+(variant-1)*4:8+(variant-1)*4]
                noise=[[float((2*vals[p*2+a]-1)*Fraction.from_float(bound)) for a in range(2)] for p in range(2)]
                if not all(abs(value)<bound for point in noise for value in point): raise ValueError("binary64 noise endpoint")
                if invalid: noise[1]=[0.0,0.0]
            group_id=numeric_base+index
            spec={"group_id":group_id,"variant":variant,"observation_id":f"{namespace}:{index:04d}:{radius_mode}:v{variant}","resolution_px":resolution,"origin_px":[resolution/2,resolution/2],"angle_rad":angles_rad,"radius_px":rr,"noise_px":noise,"noise_bound_per_axis_px":bound,"quantization_px":[0.5,1.0,2.0][index%3]}
            variants.append({"radius_mode":radius_mode,"scene":spec,"label":None if invalid else separation<10})
    return {"namespace":namespace,"group_id":f"{namespace}:{index:04d}","index":index,"panel":panel,"stratum":None if panel else index//16,"class":None if panel else ("below" if cls==0 else "at_or_above"),"band":band,"side":side,"resolution":resolution,"exact_separation":str(separation),"exact_angles_deg":[str(a) for a in angles],"raw_draw_count":16,"variants":variants}

def generate_test_group(index):
    return _group(index,TEST_NAMESPACE,TEST_SEED,20_000_000)

def generate_production_group(_index):
    raise PermissionError("supplementary production generation remains sealed")
