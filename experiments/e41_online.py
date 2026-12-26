"""Online rules receive observations and budgets, never the regime schedule."""
import random
from statistics import mean, median
from time import perf_counter_ns as clock

PROFILES=["frozen","periodic","rolling","ewma","residual","cusum","adaptive"]
RULES=["never","initial","always","periodic","threshold","expected","information"]


class Profile:
    def __init__(self,kind,initial):
        self.kind=kind
        self.value=initial
        self.recent=[]
        self.up=self.down=0.
        self.last=-10

    def update(self,actual):
        self.recent.append(actual)
        step=len(self.recent)
        residual=actual/self.value-1
        self.up=max(0.,self.up+residual-.08)
        self.down=min(0.,self.down+residual+.08)
        flag=False
        if self.kind=="frozen":
            return False
        if self.kind=="rolling":
            self.value=mean(self.recent[-3:])
            return True
        if self.kind=="ewma":
            self.value=.65*self.value+.35*actual
            return True
        if self.kind=="periodic":
            flag=step%6==0
        if self.kind=="residual":
            flag=abs(residual)>.25
        if self.kind=="cusum":
            flag=max(self.up,-self.down)>.45
        if self.kind=="adaptive":
            flag=step-self.last>=2 and (abs(residual)>.45 or
                (abs(residual)>.15 and abs(median(self.recent[-3:])/self.value-1)>.12))
        if flag:
            self.last=step
            self.value=actual
            self.up=self.down=0.
        return flag


class Search:
    def __init__(self,kind):
        self.kind=kind
        self.active=False
        self.cost=None
        self.tested=False
        self.drift=False
        self.gain=.12

    def request(self,t,demand,uncertainty,remaining):
        due=not self.tested or self.drift
        predicted=max(.02,self.gain) if not self.drift else .12
        # Units of a baseline job. One paired trial costs about two jobs.
        benefit=demand*predicted
        value=benefit*(1-uncertainty)
        investigate={"never":False,"initial":t==0,"always":True,
                     "periodic":t%6==0,"threshold":due and demand>=18,
                     "expected":due and value>2,
                     "information":due and value*(.65 if self.drift else .85)>2.25}[self.kind]
        reason=("budget" if remaining<=0 else "trial" if investigate else
                "reuse evidence" if not due else "defer")
        return reason,benefit

    def trial(self,a,b,valid):
        self.gain=1-b/a if valid else 0
        self.active=valid and self.gain>=.05
        self.tested=True
        self.drift=False
        self.cost=b if self.active else a

    def observe(self,elapsed):
        if self.cost and abs(elapsed/self.cost-1)>.25:
            self.drift=True


def stream(x,y,rng,kind):
    onset=rng.randint(6,11)
    rows=[]
    for t in range(24):
        u=t-onset
        w=[0,1,min(1,(u+1)/6),int(u%6<3),int(u%2==0),int(u<2),1,0,0,0][kind] if u>=0 else 0
        scale=1 if u<0 else {7:1.8,8:.6}.get(kind,1)
        noise=1+rng.uniform(-.04,.04)
        def blend(a,b):
            return ((1-w)*a+w*b)*scale*noise
        def pair(i):
            a,b=x["blocks"][i],y["blocks"][i]
            return (blend(a["base"],b["base"]),
                    blend(a["alt"],b["alt"])*(.55 if kind==9 and u>=0 else 1))
        valid=not w or y["spec"]["alt"]!="dropped"
        rows.append((pair(0),pair(1),valid))
    return rows,onset if kind else None


def profile(kind,rows,initial):
    start=clock()
    model=Profile(kind,initial)
    predictions=[]
    alarms=[]
    for t,(_,actual,_) in enumerate(rows):
        predictions.append(model.value)
        if model.update(actual[0]):
            alarms.append(t)
    spent=clock()-start
    return dict(pred=predictions,alarms=alarms,ns=spent)


def search(rule,rows,demand,uncertainty,reuse,budget):
    start=clock()
    policy=Search(rule)
    trials=failed=wrong=0
    charge=wasted=total=0
    actions=[]
    for t,(probe,actual,valid) in enumerate(rows):
        reason,benefit=policy.request(t,demand,uncertainty,budget-trials)
        if reason=="trial":
            trials+=1
            charge+=sum(probe)
            policy.trial(*probe,valid)
            if not policy.active:
                failed+=1
                wasted+=sum(probe)
        # Eligibility shield is mandatory even for previously admitted implementations.
        active=policy.active and valid
        cost=actual[int(active)]
        total+=reuse*cost
        policy.observe(cost)
        wrong+=int(valid and active!=(actual[1]<.95*actual[0]))
        actions.append([reason,benefit,active,policy.drift])
    ns=clock()-start
    return dict(ns=ns,actions=actions,trials=trials,failed=failed,wrong=wrong,
                charged=charge,wasted=wasted,total=total+charge+ns)


def lifetimes(q):
    rng=random.Random(87141)
    out=[]
    for f,group in enumerate(q):
        for i in range(10):
            x,y=group[i],group[i+10]
            kind=(i+f)%10
            rows,onset=stream(x,y,rng,kind)
            reuse=rng.choice([1,2,5,20])
            forecast=rng.choice([.25,.75,1.,2.])*reuse*24
            uncertainty=rng.choice([0,.3,.7])
            budget=rng.choice([1,4,24])
            initial=x["blocks"][0]["base"]
            profiles={p:profile(p,rows,initial) for p in rng.sample(PROFILES,len(PROFILES))}
            rules={p:search(p,rows,forecast,uncertainty,reuse,budget) for p in rng.sample(RULES,len(RULES))}
            out.append(dict(f=f,i=i,kind=kind,onset=onset,rows=rows,reuse=reuse,
                forecast=forecast,uncertainty=uncertainty,budget=budget,profiles=profiles,rules=rules))
    return out
