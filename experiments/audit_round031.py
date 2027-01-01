# SPDX-License-Identifier: MPL-2.0
"""Independent cohort 0 reductions. Only Standard scores Round 031."""
import argparse
import hashlib
import json
import math
import os
import statistics
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(os.environ['LOCALAPPDATA']) / 'Almagest/B32-1/Standard/0'
SIZES = dict(regression=1, math=320, english=512, ports=32, hierarchy=32,
             planning=320, memory=32, vision=32, frontier=32, anticipation=32)
RATES = {100,95,90,80,70,60,50,25,0}
DESIGNS = {'Standard': (4200000,SIZES)}
for label,start,mult in [('Comprehensive',5800000,1),('Frontier',7400000,4)]:
    sizes = dict.fromkeys(SIZES,128*mult)
    sizes.update(regression=1,math=3200*mult,english=4096*mult,planning=1280*mult)
    DESIGNS[label] = start,sizes


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def cells(name, summary, label='Standard'):
    folder = BASE.parents[1] / label / '0' / name
    require(json.loads((folder/'summary.json').read_bytes()) == summary, 'profile drift')
    manifest = (folder/'manifest.json').read_bytes()
    m = json.loads(manifest)
    start,sizes = DESIGNS[label]
    n = sizes[name]
    require(m['profile']==label and m['cohort']==0 and m['family']==name, 'scope')
    require(m['seeds']==list(range(start,start+n)), 'schedule')
    require(len(list(folder.glob('*.cell')))==summary['blocks']==n, 'cell count')
    hashes = []
    prefix = sha(manifest)
    for i,seed in enumerate(m['seeds']):
        blob = (folder/f'{i}.cell').read_bytes()
        hashes.append(sha(blob))
        key = f'{prefix}:{i}'.encode()
        require(sha(key+blob[64:]).encode()==blob[:64], 'cell integrity')
        record = json.loads(zlib.decompress(blob[64:]))
        require(record['seed']==seed, 'seed mismatch')
        yield record['raw']
    require(sha(json.dumps(hashes,separators=(',',':')).encode())==summary['evidence'], 'ledger')


def main(label='Standard'):
    print(label,'primary' if label=='Standard' else 'diagnostic only')
    profile = json.loads((BASE.parents[1]/label/'0'/'profile.json').read_bytes())
    entries = profile['entries']
    require(set(entries)==set(SIZES) and not profile['unexamined'], 'incomplete')
    counts = Counter()
    values = defaultdict(list)
    reported = {}
    bounds = {}

    def sample(k,x,y=1):
        values[k].append((x,y))

    for name,summary in entries.items():
        if label!='Standard':
            require(not summary['forecast'],'unexpected primary scores')
        reported.update(summary['forecast' if label=='Standard' else 'diagnostic'])
        bounds.update(summary['intervals'])
        for block,r in enumerate(cells(name,summary,label)):
            if name=='regression':
                require(set(r['cases'])==set('clearance anomaly constraints fit risk'.split())
                        and len(r['scenes'])==8,'regression')
            elif name=='memory':
                groups = [('revision','full repair invalidate'),('school','none diverse transplant remove balanced'),
                          ('missing unit outside absent denied lossy ambiguous','auto fixed'),
                          ('cheap mixed shift stable','resident lru adaptive'),('rare','validated compiled original'),
                          ('drift season hetero','lru archive adaptive')]
                require([(x['q']['kind'],x['q']['arm']) for x in r['rows']]==
                        [(k,a) for kinds,arms in groups for k in kinds.split() for a in arms.split()],'memory arms')
                require([x['plan'][1] for x in r['histories']]==['blind full selective repair reacquire'.split(),
                        'retained archived inaccessible removed never transplant equal'.split()],'histories')
            elif name=='anticipation':
                arms = 'anticipate diverse expected fixed frequency present random recent'.split()
                require(Counter((x['rate'],x['arm'],x['bank']==4) for x in r['rows'])==
                        Counter((p,a,b) for p in RATES for a in arms for b in (True,False)),'retention arms')
            elif name=='math':
                good = [int(x['result'].get('Ok',{}).get('answer')==x['expected'])
                        for x in r if x['expected'] is not None]
                require(len(good)==126 and all(x['expected'] is not None for x in r[:64]),'valid panel')
                sample(1,sum(good)/126)
                sample(2,(sum(good[:64:2])-sum(good[1:64:2]))/32)
                counts['protected refusals'] += sum('Err' in x['result'] for x in r if x['expected'] is None)
                counts['true conjunctions'] += sum(x['expected']=='true' for x in r[:64:2])
            elif name=='english':
                rows = r['rows']
                require([(x['k'],x['noise']) for x in rows]==[(j,0) for j in range(10)]+[(0,1)],'wordings')
                match = [x['goal']==x['result'].get('goal') for x in rows]
                failed = sum(not (match[j] and rows[j]['result'].get('answer')==r['gold']
                                  and rows[j]['result']['status']=='executed') for j in (2,3,4))
                sample(3,sum(match[2:5])/3)
                sample(4,failed*(r['typed'].get('answer')==r['gold']),failed)
                sample(5,match[0]-match[10])
                counts['unfamiliar refusals'] += sum(x['result']['status']=='refused' for x in rows[2:5])
            elif name=='vision':
                def positions(items):
                    return sorted((o['x'],o['y'],o['color'],o['shape']) for o in items)
                if positions(r['objects'])!=positions(r['detected']):
                    counts[f'geometry variant {block%4} failed'] += 1
                    counts['empty detection'] += not r['detected']
                rows = [x for x in r['rows'] if x['mode']!='missing']
                require({x['mode'] for x in rows}==set('base contrast rotation noise resolution occlusion perspective'.split())
                        and len(rows)==7,'views')
                hits = sum(x['result'].get('answer')==r['gold'] for x in rows)
                sample(6,(r['supplied'].get('answer')==r['gold'])-hits/7)
                counts['vision hits'] += hits
                for x in rows:
                    y = x['result'].get('answer')
                    high = any(t['row']=='A' and t['confidence']>=80 for t in x['tokens'])
                    counts['issued confidence >=80'] += high and y is not None
                    if y is not None and y!=r['gold']:
                        counts['wrong readings'] += 1
                        counts['wrong confidence >=80'] += any(t['row']=='A' and t['confidence']>=80 for t in x['tokens'])
            elif name=='hierarchy':
                repeat = {(x['q'][3],x['q'][2]):x for x in r['rows'] if x['q'][1]=='repeat'}
                paths = {(k,16,d) for k in ['repeat','braid','mirror','fork'] for d in (2,4,6,8)}
                paths.update(('repeat',n,6) for n in (1,181,1000))
                paths.update((k,16,2) for k in ('invalid','denied','unit'))
                require({tuple(x['q'][1:]) for x in r['rows']}==paths,'path schedule')
                def correct(d,n,a):
                    row = repeat[d,n]
                    return row['results'][a]['answers']==[(row['q'][0]+17*i)%181 for i in range(n)]
                if all(correct(d,16,'supplied') for d in (2,8)):
                    sample(7,correct(2,16,'hierarchy')-correct(8,16,'hierarchy'))
                arms = repeat[6,1000]['results']
                require(all(correct(6,1000,a) for a in arms),'recurring answers')
                sample(8,arms['hierarchy']['wall'],arms['compiled']['wall'])
            elif name=='planning':
                panel = {(x['mode'],x['rate']):x['results'] for x in r['rows']}
                require(set(panel)=={(m,p) for m in ['independent','shared'] for p in RATES}
                        | {('drift',80),('abrupt',80)},'calendars')
                require(all(set(v)==set('greedy two four eight adaptive net'.split()) for v in panel.values()),'policies')
                def won(p,a):
                    t = panel['independent',p][a]['trace']
                    return len(t)==8 and t[-1][1]<=28
                sample(9,won(100,'eight')-won(80,'eight'))
                sample(10,won(80,'eight')-won(80,'net'))
                for arm in ('net','eight'):
                    counts['shared80 '+arm] += len(panel['shared',80][arm]['trace'])==8
                for x in r['rows']:
                    if x['mode'] in ('independent','shared') and x['rate']==80:
                        counts[x['mode']+' correct signals'] += sum(
                            (j==1)==p for j,(p,_) in zip(r['jobs'][1:],x['model'][1:],strict=True))
                for p in [100,95,90,80,70,60,50,25,0]:
                    for a in ['eight','net','adaptive','four']:
                        counts[f'{p} {a}'] += won(p,a)
                counts['eight only'] += won(80,'eight') and not won(80,'net')
                counts['net only'] += won(80,'net') and not won(80,'eight')
                counts['both'] += won(80,'eight') and won(80,'net')
                counts['feasible'] += r['optimal']<=28
            elif name=='ports':
                require(len(r)==8,'port panel')
                counts['overflow'] += r[-1]['result'].get('message')=='overflow'
            elif name=='frontier':
                require(all(x[:2]==y[:2] and len(x)==4 for x,y in zip(r['grid'],r['adaptive'],strict=True)),
                        'discovery pairing')
                def confirmed(arm):
                    return sum(2*sum(x)>=len(x) and sum(y)>=6 for x,y in zip(r[arm],r['confirm'],strict=True))
                sample(11,confirmed('adaptive'),confirmed('grid'))
    require(set(values)==set(range(1,12)), 'forecast coverage')
    for i,pairs in sorted(values.items()):
        k = f'F{i:02}'
        x,y = map(sum,zip(*pairs))
        ratio = x/y
        scale = 1 if i==8 else 100
        result = scale*(ratio-(i==11))
        half = 1.96*scale*math.sqrt(len(pairs))*statistics.stdev(a-ratio*b for a,b in pairs)/y
        require(math.isclose(result,reported[k],abs_tol=1e-9),'score '+k)
        require(all(math.isclose(v,w,abs_tol=1e-9) for v,w in zip(
            [result-half,result+half],bounds[k],strict=True)), 'interval '+k)
        print(k,len(pairs),round(result,6),round(half,6))
    times = values[8]
    print('F08 totals, maxima, median paired ratio',*[list(map(f,zip(*times))) for f in (sum,max)],
          statistics.median(x/y for x,y in times))
    print('F11 totals',list(map(sum,zip(*values[11]))))
    print(dict(counts))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('profile',nargs='?',default='Standard',choices=DESIGNS)
    main(parser.parse_args().profile)
