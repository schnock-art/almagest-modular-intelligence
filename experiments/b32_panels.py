# SPDX-License-Identifier: MPL-2.0
"""Deterministic B32 panels. Evaluator labels never enter a candidate call."""
import random
import subprocess
import time
from contextlib import contextmanager
import json
import tempfile
from fractions import Fraction

import a3
import a3_tasks
import a45_tasks
import i5_plan
import i5_tasks
import language
import m6
import m6_check
import r51_check
from b3_exam import spatial
from b32_identity import ROOT

clock = time.perf_counter_ns
RATES = [100,95,90,80,70,60,50,25,0]


@contextmanager
def worker(name, folder):
    with subprocess.Popen([ROOT/f'target/release/{name}.exe'], cwd=folder,
                          stdin=-1, stdout=-1) as p:
        try:
            yield p
        finally:
            p.stdin.close()


def regression(seed,folder):
    from b31_panels import scenes
    import a12
    cases = {}
    for name in ['clearance','anomaly','constraints','fit','risk']:
        cases[name] = a12.cli('a11','run',str(ROOT/f'fixtures/a11/{name}.json'))
    return dict(cases=cases,scenes=[scenes(i) for i in range(8)])


def mathematics(seed, folder):
    from a3_tasks import clause
    rng = random.Random(seed)
    rows = []
    for i in range(32):
        n = 4+i%8
        edges = [[a,b] for a in range(n) for b in range(n)
                 if a != b and rng.random() < (.1+.1*(i%4))]
        x = rng.randrange(1,9)
        y = rng.randrange(14996,15005)
        group = [
            clause('precedes',[12,15,y,17000],'ms',[],'a','position','schedule')
            | dict(units=['s','s','ms','ms']),
            clause('route',[0,n-1,n],'node',edges,'b','range','dependency'),
            clause('member',[x,2,4,6,8],'symbol',[],'c','gate','entitlement')]
        reached = {0}
        for _ in range(n):
            reached |= {b for a,b in edges if a in reached}
        expected = str(y>15000 and n-1 in reached and x%2==0).lower()
        for k, order in [('dispatch',group),('permutation',group[1:]+group[:1])]:
            rows.append(dict(kind=k, expected=expected, size=n,
                             problem=dict(observation='case',clauses=order,budget=32)))
    for j in range(2):
        rows.extend(a3_tasks.targets(seed*2+j))
    with worker('a3',folder) as proc:
        _, out = a3.rpc(proc)('evaluate',['compiler',[r['problem'] for r in rows]])
    for row, result in zip(rows,out,strict=True):
        row['result'] = result
    return rows


def scene(seed, k, noise=0):
    doc, goal, _, gold = spatial(0,seed)
    color, side = goal['target']['color'], goal['relation']
    stem = f'{color} objects {side} of the sphere'
    text = [f'Count the {stem}.',f'How many {stem}?',
            f'What count is obtained when the {stem} are counted?',
            f'It is the {stem} that I want counted.',
            f'{stem.capitalize()} — how many?',
            f'Count the {stem} and record the humidity.',
            f'Count the {stem} except the nearest one.',
            f'How many {color} objects are {side} of it?',
            f'Count the {stem}. Actually, cancel that.',
            f'Are there no {stem}?'][k]
    if k == 9:
        goal.update(op='none',result='truth')
        gold = 'yes' if gold=='0' else 'no'
    for a,b in [('objects','objecst'),('sphere','sphre'),(side,''),('the ','')][:noise]:
        text = text.replace(a,b,1)
    return dict(k=k,noise=noise,text=text,goal=goal,gold=gold,
                result=language.ask(text,doc))


def english(seed, folder):
    import lb_dialogue
    import copy
    doc, goal, _, gold = spatial(0,seed)
    evidence = language.evidence(doc)
    question = scene(seed,0)['text']
    ambiguous = copy.deepcopy(doc)
    ambiguous['objects'].append(dict(doc['objects'][0],id='other',x=7))
    counter = copy.deepcopy(doc)
    for obj in counter['objects']:
        obj['x'] *= -1
    initial,lines = lb_dialogue.dialogue(seed)
    return dict(doc=doc, typed=language.solve(goal,evidence), gold=gold,
                plan=language.plan(goal,evidence,language.PORTS),
                ambiguous=language.ask(question,ambiguous), clarification=language.ask(question,doc),
                counter=language.ask(question,counter),conversation=[initial,lines],
                rows=[scene(seed,k) for k in range(10)]+[scene(seed,0,1)],
                dialogue=lb_dialogue.trial(seed))


def hierarchy(seed, folder):
    rng = random.Random(seed)
    rows = []
    start = clock()
    with worker('a45',folder) as proc:
        m6.rpc(proc,a45_tasks.request((1,'repeat',1,2),'direct'))
        setup = clock()-start
        for family in ['repeat','braid','mirror','fork','denied','unit','invalid']:
            for d in ([2,4,6,8] if family in ['repeat','braid','mirror','fork'] else [2]):
                for n in ([1,16,181,1000] if family=='repeat' and d==6 else [16]):
                    q = [seed,family,n,d]
                    arms = ['direct','hierarchy','supplied','compiled','memo','cse','flat']
                    rng.shuffle(arms)
                    rows.append(dict(q=q,results={a:m6.rpc(proc,a45_tasks.request(q,a)) for a in arms}))
    return dict(setup=setup,rows=rows)


def planning(seed, folder):
    rng = random.Random(seed)
    jobs = [rng.choice([1,2])]
    for j in range(7):
        jobs.append(jobs[-1] if rng.random()<(.9 if seed%2 else .55) else 3-jobs[-1])
    hazard = [.0,.1,.25][seed%3]
    revisions = [False]+[rng.random()<hazard for _ in range(7)]
    u = [rng.random() for _ in jobs]
    rows = []
    for mode in ['independent','shared','drift','abrupt']:
        for rate in (RATES if mode in ['independent','shared'] else [80]):
            def signal(i):
                p = dict(independent=rate/100,shared=rate/100,drift=1-i/8,
                         abrupt=float(i<4))[mode]
                good = (u[0] if mode=='shared' else u[i]) < p
                return [int((jobs[i]==1)==good), hazard]
            model = [signal(i) for i in range(8)]
            arms = ['greedy','net','two','four','eight','adaptive']
            rng.shuffle(arms)
            rows.append(dict(mode=mode,rate=rate,model=model,
                             results={a:i5_plan.episode(a,jobs,revisions,model) for a in arms}))
    return dict(jobs=jobs,revisions=revisions,optimal=i5_plan.reference(jobs,revisions),rows=rows)


def memory(seed,folder):
    rows = []
    with worker('m6',folder) as proc:
        for kind, arms, n in [
                ('revision','full repair invalidate',1),
                ('school','none diverse transplant remove balanced',196),
                *[(k,'auto fixed',1) for k in 'missing unit outside absent denied lossy ambiguous'.split()],
                *[(k,'resident lru adaptive',100) for k in 'cheap mixed shift stable'.split()],
                ('rare','validated compiled original',100)]:
            for a in arms.split():
                q = dict(kind=kind,arm=a,n=n,seed=seed,cap=[2,4,8][seed%3])
                rows.append(dict(q=q,result=m6.rpc(proc,q)))
    for k in ['drift','season','hetero']:
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            with worker('r51',temp) as proc:
                for a in ['lru','archive','adaptive']:
                    q = dict(kind=k,arm=a,n=100,seed=seed,cap=4,cold=16)
                    rows.append(dict(q=q,result=m6.rpc(proc,q)))
    import r51
    from pathlib import Path
    histories = []
    for kind,n,arms in [('restore',1,'blind full selective repair reacquire'),
                        ('experience',64,'retained archived inaccessible removed never transplant equal')]:
        plan = [[seed,kind,n,4,16],arms.split()]
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            data = r51.measure(plan,Path(tmp))
            r51.audit_cell(plan,data,Path(tmp))
            histories.append(dict(plan=plan,data=data,
                                  files={k:(Path(tmp)/k).read_bytes().hex() for k in data['files']}))
    return dict(rows=rows,histories=histories)


def anticipation(seed,folder):
    import i5_probes as p
    rng = random.Random(seed)
    raw = rng.randbytes(1000)
    past = rng.choices(range(4),k=64)
    target = rng.randrange(4)
    rows = []
    for rate in RATES:
        model = [(rate if j==target else (100-rate)/3) for j in range(4)]
        for arm in p.ARMS:
            blob = p.retain(raw,arm,model,past,seed)
            fields = p.unpack(blob)
            for bank in [target,4]:
                questions = [(i,i+1,op) for i in range(32*bank,32*bank+31)
                             for op in ['sum','xor','product']]
                rows.append(dict(rate=rate,arm=arm,bank=bank,blob=blob.hex(),
                                 answers=p.recover(fields,questions)))
    return dict(raw=raw.hex(),rows=rows,options=p.options(seed))


def vision(seed,folder):
    import l3_ground as g
    import l3_data as data
    import numpy as np
    cv = g.cv
    rgb,tokens,_ = data.instruments(seed)
    h,w = rgb.shape[:2]
    goal = ['read','a']
    def read(t):
        try:
            return g.instrument(goal,t,True)
        except ValueError as e:
            return dict(reason=str(e))
    rows = []
    with g.Engine() as engine:
        for mode in ['base','contrast','rotation','noise','resolution','occlusion','perspective','missing']:
            img = rgb.copy()
            if mode=='contrast':
                img = (img*.3+120).astype('uint8')
            if mode=='rotation':
                img = cv.warpAffine(img,cv.getRotationMatrix2D((w/2,h/2),4,1),(w,h),borderValue=(255,)*3)
            if mode=='noise':
                img = np.clip(img+np.random.default_rng(seed).normal(0,24,img.shape),0,255).astype('uint8')
            if mode=='resolution':
                img = cv.resize(img,(w//2,2*(h//4)))
            if mode=='occlusion':
                img[:h//2,w//3:w//3+12] = 255
            if mode=='perspective':
                src = np.float32([[0,0],[w,0],[0,h],[w,h]])
                dst = np.float32([[15,4],[w-8,0],[0,h],[w,h-8]])
                img = cv.warpPerspective(img,cv.getPerspectiveTransform(src,dst),(w,h),borderValue=(255,)*3)
            if mode=='missing':
                img[:h//2] = 255
            evidence = g.acquire(engine,img,goal,g.context(img))
            ctx = g.context(img)
            rows.append(dict(mode=mode,tokens=evidence['tokens'],result=read(evidence['tokens']),
                             language=g.decide(g.parse('Read instrument A'),evidence,ctx),
                             stale=g.decide(goal,evidence,dict(ctx,revision=99))))
    image,objects = data.geometry(seed)
    try:
        detected = g.detect(image)
    except ValueError:
        detected = []
    return dict(gold=data.readings(seed)[0]*100,supplied=read(tokens),rows=rows,
                misleading=read([dict(tokens[0],text='A 59.9 C')]),
                objects=objects,detected=detected)


def frontier(seed,folder):
    regions = [(k,n) for k in range(5) for n in range(5)]
    def observe(r,j,phase):
        row = scene(f'{seed}/{r}/{phase}/{j}',*regions[r])
        return row['result'].get('goal') != row['goal']
    start = clock()
    grid = [[observe(r,j,'search') for j in range(4)] for r in range(len(regions))]
    adaptive = [x[:2] for x in grid]
    t = clock()
    for _ in range(2*len(grid)):
        def priority(r):
            x = adaptive[r]
            adjacent = [adaptive[j] for j in [r-1,r+1] if j>=0 and j//5==r//5]
            return (1+sum(x)/len(x)+sum(sum(y)/len(y) for y in adjacent)/4)/len(x)
        r = max(range(len(grid)),key=priority)
        j = len(adaptive[r])
        adaptive[r].append(grid[r][j] if j<4 else observe(r,j,'search'))
    elapsed = clock()-t
    confirm = [[observe(r,j,'confirm') for j in range(8)] for r in range(len(grid))]
    return dict(grid=grid,adaptive=adaptive,confirm=confirm,allocation_ns=elapsed,total_ns=clock()-start,
                calls=300+sum(max(0,len(x)-4) for x in adaptive))


def ports(seed,folder):
    import a12
    rng = random.Random(seed)
    rows = []
    with worker('a12-bench',folder) as p:
        for request,expected in a12.cases(rng):
            rows.append(dict(request=request,expected=expected,result=a12.exchange(p,request)))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        from pathlib import Path
        path = Path(tmp)/'task.json'
        for n in [1,4,12]:
            values = [Fraction(rng.randint(-99,99),rng.randint(1,10**min(n,3))) for _ in range(n+1)]
            steps = [dict(op='input',data=dict(rational=[v.numerator,v.denominator])) for v in values]
            total = values[0]
            last = 0
            for i,v in enumerate(values[1:],1):
                steps.append(dict(op='math',function='rat_add' if i%2 else 'rat_mul',args=[last,i]))
                last = len(steps)-1
                total = total+v if i%2 else total*v
            request = dict(schema='ami.a11.v1',domain='typed.v1',observation='local',steps=steps)
            path.write_text(json.dumps(request))
            proc = subprocess.run([a12.AMI,'a11','run',path],capture_output=True,timeout=10)
            rows.append(dict(request=request,expected=[total.numerator,total.denominator],
                             result=json.loads(proc.stdout or proc.stderr)))
    return rows


PANELS = dict(regression=regression,math=mathematics,english=english,hierarchy=hierarchy,planning=planning,ports=ports,
              memory=memory,vision=vision,frontier=frontier,anticipation=anticipation)
