"""Serial batches. Frozen substitutes appear only in leave-one-out controls."""
import json
import subprocess
from time import perf_counter_ns as now

from a2_freeze import AMI, ROOT, evidence, frame, panel, ideal, np
from a2_audit import oracle
from m314_store import digest, encode

WORKER = ROOT/"target/release/e4.exe"
# prefix, width, exclusive independent requests per stage, replacement options
CASES = {
    "tiny": (98,3,dict(fresh=60000,convert=8000,lookup=50000),["reuse","hand"]),
    "dense": (98,1024,dict(fresh=25000,convert=10000,validate=3000),["reuse","hand"]),
    "copies": (98,4096,dict(convert=25000,fresh=500,validate=600),["reuse","hand"]),
    "small-index": (22,0,dict(candidates=125000,plan=55000,execute=120000),[]),
    "large-index": (98,0,dict(candidates=125000,plan=55000,execute=120000),[]),
    "history": (98,0,dict(rebind=2000,execute=400000,template=8000),[]),
    "balanced": (98,0,dict(execute=150000,plan=80000,check=290000),[]),
    "routes": (98,0,dict(capacity=8000,constraints=150,execute=10000),["capacity_cached"]),
    "algebra": (98,0,dict(integral=3500,constraints=600,check=50000),["integral_cached"]),
    "shift": (98,3,dict(fresh=70000,candidates=5000),["reuse","hand"]),
}
VISUAL = {"panel": (170,340,"file"), "boundary": (100,250,"pipe"),
          "mixed": (210,320,"pipe")}
NAMES = list(CASES)+list(VISUAL)


def counts(name, hold=False):
    if name in CASES:
        if name=="shift" and hold:
            return dict(fresh=1000,candidates=130000)
        return CASES[name][2]
    d = dict(acquire=1,extract=1,bridge=1,verify=1)
    if name=="mixed":
        d["capacity"]=14000
    return d


def options(name):
    if name in CASES:
        return CASES[name][3]+["repeat","corrupt"]
    return (["persistent","fixed"] if name=="panel" else ["file","fixed"])+["repeat","corrupt"]


def image(a,b,i=0):
    rgb=np.full((400,840,3),255,np.uint8)
    rgb[:,:800]=panel(a/10,b/10)
    item=frame(rgb,"a2",i,i*100000000,"fixture.ns")
    item.meta["id"]=f"a2/1/{i}/"+digest(rgb.tobytes())[:32]
    return item


def check(record, result):
    expected=oracle(record,"joint")
    if not isinstance(expected,dict) or result.get("Ok")!=expected:
        raise ValueError(("protected answer mismatch",expected,result))
    return expected["answer"]


class Jobs:
    def __init__(self,engine,worker,path):
        self.engine,self.worker,self.path=engine,worker,path
        self.frozen={}
        for name,(a,b,_) in VISUAL.items():
            item=image(a,b)
            record=evidence(engine,item,[0,0,800,400])
            result=self.rpc("fresh",record)
            check(ideal(record,a,b),result)
            self.frozen[name]=item,record,result

    def rpc(self,kind,data):
        self.worker.stdin.write(encode([kind,data])+b"\n")
        self.worker.stdin.flush()
        return json.loads(self.worker.stdout.readline())

    def run(self,name,arm,hold):
        trace={}
        nested={}
        completed={}
        valid=True
        if name in VISUAL:
            item,record,result=self.frozen[name]
            a,b,bridge=VISUAL[name]
        else:
            level,width,_,_=CASES[name]
        for stage,n in counts(name,hold).items():
            if arm=="omit-"+stage:
                continue
            if arm=="trace":
                start=now()
            if arm=="corrupt" and stage==next(iter(counts(name,hold))) and name in CASES:
                # A dropped batch cannot satisfy the execution receipt.
                continue
            if stage=="acquire":
                item=image(a,b)
            elif stage=="extract":
                if arm=="trace":
                    class Probe:
                        def extract(_,child,timed=False):
                            tokens,detail=self.engine.extract(child,timed=True)
                            nested.update(detail)
                            return tokens,detail
                    sensor=Probe()
                else:
                    sensor=self.engine
                record=evidence(sensor,item,[0,0,800,400])
            elif stage=="bridge":
                if arm=="file" or (bridge=="file" and arm not in ("persistent","fixed")):
                    self.path.write_bytes(encode([record]))
                    result=json.loads(subprocess.check_output([AMI,"a2","batch","joint",self.path,"fresh"]))[0]
                else:
                    result=self.rpc("fixed" if arm=="fixed" else "fresh",record)
            elif stage=="verify":
                if arm=="corrupt":
                    result["Ok"]["source"]="stale"
                    valid=result.get("Ok")==oracle(record,"joint")
                    continue
                check(record,result)
                if (record,result)!=self.frozen[name][1:]:
                    raise ValueError("evidence drift")
            else:
                op=arm if (stage=="fresh" and arm in ("hand","reuse")) or arm==stage+"_cached" else stage
                row=self.rpc("probe",[98 if name in VISUAL else level,
                                      0 if name in VISUAL else width,op,n])
                if isinstance(row,list) and not row[0]>0:
                    raise ValueError("empty probe")
            if arm=="trace":
                trace[stage]=now()-start
            completed[stage]=n
        if not arm.startswith("omit-"):
            valid=valid and completed==counts(name,hold)
        return trace,nested,valid
