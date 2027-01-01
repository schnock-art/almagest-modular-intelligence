# SPDX-License-Identifier: MPL-2.0
"""Second arithmetic and binding checks from saved observations, without RPC."""
from fractions import Fraction
from collections import deque


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def clause(c):
    v = [x*{'s':1000,'cm':10}.get(u,1) for x,u in zip(c['ports'],c['units'],strict=True)]
    if c['goal']=='route':
        start,end,n = v
        pending = deque([start])
        seen = set()
        while pending:
            a = pending.popleft()
            if a not in seen:
                seen.add(a)
                pending.extend(y for x,y in c['links'] if x==a)
        return end in seen
    if c['goal']=='member':
        return v[0] in set(v[1:])
    if c['goal']=='precedes':
        return v[2]>v[1]
    if c['goal']=='closed':
        return not any(v[b]<v[a] for a,b in c['links'])
    raise ValueError('unregistered primitive')


def audit(name,raw):
    if name=='math':
        check(len(raw)==154,'A3 length')
        for i,r in enumerate(raw):
            p = r['problem']
            if r['expected'] is not None:
                check(r['expected']==str(all([clause(c) for c in p['clauses']])).lower(),'A3 reference')
            if i<64 and i%2:
                x = raw[i-1]['problem']['clauses']
                check(x[1:]+x[:1]==p['clauses'],'unmatched composition')
    elif name=='english':
        check(len(raw['rows'])==11,'language length')
        for row in raw['rows']:
            g = row['goal']
            obs = raw['doc']['objects']
            anchor, = [o['x'] for o in obs if o['shape']=='sphere']
            n = sum(o['color']==g['target']['color'] and
                    (o['x']<anchor if g['relation']=='left' else o['x']>anchor) for o in obs)
            expected = str(n) if g['op']=='count' else ('yes' if n==0 else 'no')
            check(expected==row['gold'],'language gold')
    elif name=='ports':
        for row in raw:
            if isinstance(row['expected'],list):
                values = []
                for step in row['request']['steps']:
                    if step['op']=='input':
                        values.append(Fraction(*step['data']['rational']))
                    else:
                        a,b = (values[i] for i in step['args'])
                        values.append(a+b if step['function']=='rat_add' else a*b)
                check(values[-1]==Fraction(*row['expected']),'rational gold')
    elif name=='hierarchy':
        check(len(raw['rows'])==22,'hierarchy schedule')
        for row in raw['rows']:
            check(set(row['results'])==set('direct hierarchy supplied compiled memo cse flat'.split()),'arm loss')
            seed,family,n,d = row['q']
            if family=='repeat':
                # Every [reflect, add, identity, identity] pair cancels.
                expected = [(seed+j*17)%181 for j in range(n)]
                for a in ['hierarchy','compiled']:
                    r = row['results'][a]
                    if r['answers']!=expected:
                        from a45_tasks import audit_path
                        check(audit_path(row['q'],a,r)['errors']>0,'timing oracle disagreement')
    elif name=='planning':
        check(len(raw['rows'])==20,'planning schedule')
        for row in raw['rows']:
            check(len(row['model'])==8 and len(row['results'])==6,'planning arms')
            if row['mode']=='independent' and row['rate'] in (0,100):
                check(all((p==int(job==1))==(row['rate']==100)
                          for (p,_),job in zip(row['model'],raw['jobs'])),'reliability endpoints')
    elif name=='vision':
        check(len(raw['rows'])==8,'vision schedule')
    elif name=='memory':
        check(len(raw['histories'])==2 and len(raw['rows'])==46,'memory schedule')
    elif name=='anticipation':
        check(len(raw['rows'])==144,'retention schedule')
    elif name=='frontier':
        check(len(raw['confirm'])==25,'confirmation schedule')
