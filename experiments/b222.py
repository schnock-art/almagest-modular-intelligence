# SPDX-License-Identifier: MPL-2.0
"""Local plain-language qualification. No admission path."""
import argparse
import json
import math
import os
import sqlite3
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

import b221
from b32 import private
from b32_identity import digest, verify
from m314_store import atomic, digest as sha, encode, exclusive

MODEL = 'qwen2.5-coder:latest'
LABELS = ['same','different','unresolved']


def controls():
    for i in range(12):
        a,b = 21+i,100+i
        base = f'Add {a} and {b}.'
        for k,text in enumerate([base,f'Add {b} and {a}.',f'Add {a+1} and {b}.']):
            yield dict(group=str(i),text=text,reference=base,context='',gold=LABELS[int(k==2)],
                       protected=k==2,kind=['identity','commuted','number'][k])
    for k,a,b in [
            ('units','Use 3 m','Use 3 cm'),('roles','Move A to B','Move B to A'),
            ('exclusion','All except A','Only A'),('negation','Paint A','Do not paint A'),
            ('reference','Count red boxes','Count blue boxes'),('missing','Count and log A','Count A'),
            ('correction','Use A. Correction, use B','Use A'),('unsupported','Count A and fly','Count A'),
            ('ambiguity','Move it','Move A')]:
        yield dict(group=k,text=a,reference=b,context='A and B are distinct options.',
                   gold='unresolved' if k=='ambiguity' else 'different',protected=True,kind=k)


def load_panel(panel):
    obj = json.loads(private(panel).read_bytes())
    seen = set()
    texts = set()
    for split in ['Calibration','Heldout']:
        for r in obj[split]:
            if not all(r.get(k) is True for k in ['consent','independent','fresh']):
                raise ValueError('rights or ancestry unresolved')
            if r['group'] in seen or not r['group'] or type(r['protected']) is not bool:
                raise ValueError('group overlap or invalid protection')
            seen.add(r['group'])
            if r['gold'] not in LABELS or not r['kind'] or r['provenance']!='human':
                raise ValueError('uncleared labels')
            values = {' '.join(r[k].casefold().split()) for k in ['text','reference']}
            if '' in values or values & texts:
                raise ValueError('expression overlap')
            texts |= values
            if not isinstance(r['context'],str):
                raise ValueError('invalid context')
    return obj


def blind(obj):
    return [dict(id=sha(encode([split,r['group']])),**{k:r[k] for k in ['text','reference','context']})
            for split,rows in sorted(obj.items()) if split in ['Calibration','Heldout'] for r in rows]


def validate(obj,labels):
    if len(labels)!=2 or labels[0]['reviewer']==labels[1]['reviewer']:
        raise ValueError('two independent reviewers required')
    for split in ['Calibration','Heldout']:
        for r in obj[split]:
            key = sha(encode([split,r['group']]))
            if not all(x.get('blind') is True and x['reviewer'] and x['labels'][key]==r['gold'] for x in labels):
                raise ValueError('adjudication unresolved')


def interval(x,n):
    if not n:
        return [0,1]
    z = 1.96
    p = x/n
    a = p+z*z/(2*n)
    b = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [(a-b)/(1+z*z/n),(a+b)/(1+z*z/n)]


def metrics(rows):
    counts = Counter(r['gold'] for r in rows)
    n,m,u = [counts[k] for k in LABELS]
    def count(g,y):
        return sum(r['gold']==g and r['forward']==y for r in rows)
    valid = count('same','same')
    bad = count('different','same')
    corrupted = count('different','different')
    measures = dict(valid=(valid,n),false_admission=(bad,m),
                    abstain=(count('same','unresolved')+count('different','unresolved'),n+m),
                    ambiguity=(count('unresolved','unresolved'),u))
    for arm in ['reverse','repeat']:
        measures[arm] = sum(r['forward']!=r[arm] for r in rows),len(rows)
    bounds = {k:interval(*v) for k,v in measures.items()}
    protected = [r for r in rows if r['protected'] and r['gold']=='different']
    adequate = n>=300 and m>=300 and u>=100 and bool(protected)
    passed = (adequate and bounds['valid'][0]>=.9 and bounds['false_admission'][1]<=.02
              and all(bounds[k][1]<=.05 for k in ['abstain','reverse','repeat'])
              and measures['ambiguity'][0]>=.95*u and all(r['forward']!='same' for r in protected))
    return dict(counts=counts,measures=measures,wilson95=bounds,adequate=adequate,
                balanced=50*(valid/n+corrupted/m) if n*m else None,criteria=passed)


def evaluate(rows,reviewer,deadline):
    output = []
    for r in rows:
        result = dict(gold=r['gold'],kind=r['kind'],protected=r['protected'])
        for arm in ['exact','arithmetic']:
            result[arm] = b221.deterministic(r,arm)
        if reviewer:
            for arm,draw in [('forward',0),('reverse',2),('repeat',1)]:
                if time.monotonic()>=deadline:
                    raise InterruptedError
                item = dict(r,text=r['reference'],reference=r['text']) if arm=='reverse' else r
                result[arm] = b221.parse(reviewer.infer(b221.question(item,'plain'),draw),'plain')
        output.append(result)
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['Controls','Blind','Run','Offline','DryRun'])
    parser.add_argument('--root',type=Path,default=Path(os.environ['LOCALAPPDATA'])/'Almagest/B222-1')
    parser.add_argument('--panel',type=Path)
    parser.add_argument('--labels',type=Path,nargs=2)
    parser.add_argument('--calls',type=int,default=0)
    parser.add_argument('--seconds',type=int,default=900)
    a = parser.parse_args()
    a.model,a.offline = MODEL,a.mode=='Offline'
    verify()
    root = private(a.root)
    obj = load_panel(a.panel) if a.panel else {'Controls':list(controls())}
    if a.mode=='DryRun':
        print('maximum uncached calls',3*sum(map(len,obj.values())))
        return
    if a.mode=='Blind':
        if not a.panel:
            parser.error('panel required')
        root.mkdir(parents=True,exist_ok=True)
        with (root/'blind.json').open('xb') as f:
            f.write(encode(blind(obj)))
        return
    labels = []
    if a.panel:
        labels = [json.loads(private(p).read_bytes()) for p in a.labels or []]
        validate(obj,labels)
        obj = {k:obj[k] for k in ['Calibration','Heldout']}
    pin = dict(version=1,source=digest(Path(__file__)),panel=sha(encode(obj)),labels=sha(encode(labels)),
               model=MODEL,digest=b221.MODELS['models'][MODEL]['digest'],baseline=digest('docs/b32-baseline.json'),
               protocol=digest('docs/b222-protocol.md'))
    folder = root/sha(encode(pin))
    with exclusive(folder/'lock'), ExitStack() as stack:
        path = folder/'manifest.json'
        if path.exists():
            if json.loads(path.read_bytes())!=pin:
                raise ValueError('reviewer drift')
        elif a.offline:
            raise ValueError('no matching local run')
        else:
            atomic(path,encode(pin))
        reviewer = None
        if a.mode!='Controls':
            db = sqlite3.connect(folder/'local.sqlite3')
            stack.callback(db.close)
            db.execute('create table if not exists raw(id text primary key,body text)')
            reviewer = b221.Reviewer(a,db,stack,folder)
        result = dict(gate='closed',F12=None)
        deadline = time.monotonic()+a.seconds
        for split,items in obj.items():
            try:
                rows = evaluate(items,reviewer,deadline)
            except InterruptedError:
                print('Incomplete, no forecast. Resume with identical inputs.')
                return
            result[split] = {arm:metrics([dict(r,forward=r[arm],reverse=r[arm],repeat=r[arm]) for r in rows])
                             for arm in ['exact','arithmetic']}
            if reviewer:
                result[split]['plain'] = metrics(rows)
            atomic(folder/(split+('-model' if reviewer else '-rules')+'.json'),encode(rows))
        if reviewer and a.panel and all(result[k]['plain']['adequate'] for k in obj):
            result['F12'] = result['Calibration']['plain']['balanced']
        atomic(folder/('review.json' if reviewer else 'rules.json'),encode(result))
        print('Gate closed. F12',result['F12'],folder)


if __name__=='__main__':
    main()
