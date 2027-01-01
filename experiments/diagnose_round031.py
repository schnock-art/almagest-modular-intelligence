# SPDX-License-Identifier: MPL-2.0
"""Post-hoc sensitivity analyses on audited cohort 0. No candidate calls."""
import json
from collections import Counter, defaultdict
from statistics import mean, median, stdev

from audit_round031 import BASE, DESIGNS, cells, require


def describe(label):
    data = json.loads((BASE.parents[1]/label/'0/profile.json').read_bytes())['entries']
    print(label)
    geometry = Counter()
    confidence = Counter()
    for i,r in enumerate(cells('vision',data['vision'],label)):
        if i%4==3:
            key = lambda o: (o['x'],o['y'])
            for a,b in zip(sorted(r['objects'],key=key), sorted(r['detected'],key=key),strict=True):
                geometry[b['x']-a['x'],b['y']-a['y'],a['shape']==b['shape'],a['color']==b['color']] += 1
        for x in r['rows']:
            if x['mode']=='missing':
                continue
            y = x['result'].get('answer')
            if y is not None:
                high = any(t['row']=='A' and t['confidence']>=80 for t in x['tokens'])
                confidence[high,y==r['gold']] += 1
    print('half size dx,dy,shape match,color match',geometry,'confidence >=80,correct',confidence)
    cost = defaultdict(list)
    for r in cells('memory',data['memory'],label):
        for row in r['rows']:
            q = row['q']
            if q['kind']=='cheap':
                cost[q['arm']].append(row['result']['wall'])
    for arm,t in cost.items():
        print('cheap ns',arm,'mean median max',round(mean(t)),median(t),max(t))
    contrasts = defaultdict(list)
    for i,r in enumerate(cells('planning',data['planning'],label)):
        def difference(row):
            def success(a):
                return len(row['results'][a]['trace'])==8
            return success('eight')-success('net')
        delta = {(x['mode'],x['rate']):difference(x) for x in r['rows']}
        gap = delta['independent',80]
        contrasts['shared 80'].append(delta['shared',80])
        contrasts['shared minus independent gap'].append(delta['shared',80]-gap)
        contrasts['independent 90'].append(delta['independent',90])
        contrasts['persistence .90' if i%2 else 'persistence .55'].append(gap)
        seed = DESIGNS[label][0]+i
        contrasts['hazard '+str([0,.1,.25][seed%3])].append(gap)
    for k,x in contrasts.items():
        require(len(x)>30,'insufficient blocks')
        print(k,len(x),round(100*mean(x),3),'+/-',round(196*stdev(x)/len(x)**.5,3),'pp')


if __name__=='__main__':
    for profile in DESIGNS:
        describe(profile)
