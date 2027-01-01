# SPDX-License-Identifier: MPL-2.0
"""Family-isolated local operator. Evidence and examiner seals are separate."""
import argparse
import html
import json
import os
import shutil
import time
from pathlib import Path

import psutil
from b32_identity import ROOT, digest, verify
from b32_audit import audit
from b32_panels import PANELS
from b32_score import score, aggregate
from m314_store import atomic, digest as sha, encode, exclusive, read, save

# Blocks per family. Extended profiles are disjoint.
SIZES = dict(regression=[1]*5,math=[1,6,320,3200,12800],english=[1,8,512,4096,16384],
             ports=[1,2,32,128,512],hierarchy=[1,2,32,128,512],
             planning=[1,4,320,1280,5120],memory=[1,2,32,128,512],
             vision=[1,2,32,128,512],frontier=[1,2,32,128,512],anticipation=[1,2,32,128,512])
PROFILES = ['Reserved','Smoke','Standard','Comprehensive','Frontier']
CASES = dict(regression=13,math=154,english=11,ports=8,hierarchy=22,planning=20,memory=58,
             vision=8,frontier=400,anticipation=144)
PROVENANCE = dict(regression='P0 A11 and B31',math='P1 established, P3 paired conjunction',english='P1 scenes, P2/P3 wording and L4B',
                  ports='P1 graded, P3 rational',hierarchy='P1 established, P2 scale',
                  planning='P3 calendars on I5',memory='P1 workloads and P2 capacity',
                  vision='P1 M4 and L3, P2 distortions',frontier='P2 discovery and confirmation',
                  anticipation='P2 forecast weights')


def private(path):
    path = Path(path).resolve()
    if ROOT==path or ROOT in path.parents or any((p/'.git').exists() for p in [path,*path.parents]):
        raise ValueError('private root required outside checkouts')
    return path


def manifest(name,profile,cohort):
    j = PROFILES.index(profile)
    if not 0<=cohort<80:
        raise ValueError('cohort 0..79')
    base = 1000000+(j*80+cohort)*20000
    sources = list((ROOT/'experiments').glob('b32*.py'))+list((ROOT/'docs').glob('b32-*.json'))
    sources += [ROOT/'docs/b32-protocol.md']
    sources += [ROOT/'target/release/a12-bench.exe',ROOT/'scripts/exam32.ps1']
    sources += [ROOT/f'fixtures/a11/{k}.json' for k in ['clearance','anomaly','constraints','fit','risk']]
    return dict(version='1.1',profile=profile,family=name,cohort=cohort,
                seeds=list(range(base,base+SIZES[name][j])),
                examiner={p.name:digest(p) for p in sorted(sources)},
                runtime=dict(timer=time.get_clock_info('perf_counter').resolution,
                             cpu=psutil.cpu_count(),ram=psutil.virtual_memory().total))


def report(path,obj):
    rows = ''.join(f"<tr><td>{html.escape(k)}<td>{v['blocks']}<td>{v['mean']:.6g}<td>{v['ci95']}"
                   for k,v in obj['curves'].items())
    page = """<!doctype html><meta charset=utf-8><title>The Limits of the Map</title>
<style>body{max-width:70em;margin:4em auto;background:#102934;color:#faf1d6;font:16px system-ui}
h1{font:42px Georgia}input,button{padding:.7em}td,th{padding:.45em;text-align:left}
tr:nth-child(even){background:#1d414a}pre{white-space:pre-wrap}</style>
<h1>The Limits of the Map</h1><p>AMI-Baseline-02 · local observations · no combined score</p>
<pre>""" + html.escape(json.dumps({k:v for k,v in obj.items() if k!='curves'},indent=2)) + """
</pre><input placeholder="Filter metrics" oninput="for(let r of document.querySelectorAll('tbody tr'))r.hidden=!r.innerText.toLowerCase().includes(this.value.toLowerCase())">
<table><thead><tr><th>Measure<th>Blocks<th>Mean<th>Approx. 95% interval</thead><tbody>""" + rows + '</tbody></table>'
    atomic(path/'profile.html',page.encode())


def example(name,raw):
    if name=='english':
        for r in raw['rows']:
            if r['result'].get('goal')!=r['goal'] and r['k']<=4:
                return dict(request=r['text'],expected=r['gold'],observed=r['result'],typed=raw['typed'])
    elif name=='math':
        for r in raw:
            if r['expected']!=r['result'].get('Ok',{}).get('answer') or (
                    r['expected'] is None and 'Ok' in r['result']):
                return r
    elif name=='ports':
        for r in raw:
            if 'code' in r['result']:
                return r
    elif name=='vision':
        for r in raw['rows']:
            if r['mode']!='missing' and r['result'].get('answer')!=raw['gold']:
                return dict(example=r,expected=raw['gold'])


def prepare(args,name):
    spec = manifest(name,args.profile,args.cohort)
    spec['affinity'] = psutil.Process().cpu_affinity()
    root = private(args.root/args.profile/str(args.cohort)/name)
    size = len(spec['seeds'])
    if args.mode in ['DryRun','Preflight']:
        print(name,size,'blocks',size*CASES[name],'cases',round(shutil.disk_usage(root.anchor).free/2**30,1),'GiB free')
        return
    with exclusive(root/'lock'):
        file = root/'manifest.json'
        if not file.exists():
            if args.mode not in ['Run','Resume'] or any(p.name!='lock' for p in root.iterdir()):
                raise ValueError('no manifest, use Run on an empty family')
            atomic(file,encode(spec))
        elif args.mode=='Run':
            raise ValueError('existing manifest, use Resume')
        if json.loads(file.read_bytes())!=spec:
            raise ValueError('manifest mismatch')
        return spec,root


def run(args,name,prepared=None):
    state = prepared or prepare(args,name)
    if not state:
        return
    spec,root = state
    size = len(spec['seeds'])
    with exclusive(root/'lock'):
        if json.loads((root/'manifest.json').read_bytes())!=spec:
            raise ValueError('changed manifest')
        prefix = sha(encode(spec))
        if args.mode=='Status':
            print(name,len(list(root.glob('*.cell'))),size)
            return
        if args.mode=='Trace':
            print(json.dumps(read(root/f'{args.index}.cell',prefix+':'+str(args.index)),indent=2))
            return
        start = time.monotonic()
        rows = []
        examples = {}
        seconds = storage = 0
        checks = []
        for i,seed in enumerate(spec['seeds']):
            path = root/f'{i}.cell'
            key = prefix+':'+str(i)
            if not path.exists():
                if args.mode not in ['Run','Resume']:
                    raise ValueError('incomplete family')
                if (time.monotonic()-start>=args.seconds or storage>=args.mib*2**20
                        or psutil.virtual_memory().available<args.reserve*2**20
                        or shutil.disk_usage(root).free<256*2**20):
                    print(name,'budget stop',i,size)
                    return
                t = time.perf_counter()
                raw = PANELS[name](seed,root)
                save(path,key,dict(seed=seed,raw=raw,seconds=time.perf_counter()-t))
            record = read(path,key)
            if record['seed']!=seed:
                raise ValueError('wrong seed')
            checks.append(digest(path))
            audit(name,record['raw'])
            rows.append(score(name,record['raw']))
            if len(examples)<3 and (sample:=example(name,record['raw'])):
                examples[str(i)] = sample
            seconds += record['seconds']
            storage += path.stat().st_size
            if (i+1)%100==0:
                print(name,i+1,size,flush=True)
        result = dict(profile=args.profile,family=name,cohort=args.cohort,blocks=size,
                      evidence=sha(encode(checks)),seconds=seconds,bytes=storage,cases=size*CASES[name],
                      provenance=PROVENANCE[name],examples=examples,
                      **aggregate(rows,args.profile=='Standard' and args.cohort==0))
        out = root/'summary.json'
        if out.exists():
            if json.loads(out.read_bytes())!=result:
                raise ValueError('saved reduction differs')
        elif args.mode=='Audit':
            raise ValueError('missing summary')
        else:
            atomic(out,encode(result))
        if args.mode!='Audit':
            report(root,result)
        print(name,size,round(seconds,3),'s',storage,'bytes',args.mode,'OK')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode',choices='Preflight DryRun Run Resume Status Audit Analyze Trace'.split())
    p.add_argument('profile',choices=PROFILES[1:])
    p.add_argument('--root',type=Path,default=Path(os.environ['LOCALAPPDATA'])/'Almagest/B32-1')
    p.add_argument('--family',choices=['all',*PANELS],default='all')
    for k,v in dict(seconds=3600,mib=4096,reserve=512,cohort=0,index=0,cpus=1).items():
        p.add_argument('--'+k,type=int,default=v)
    args = p.parse_args()
    if args.cpus<1 or args.reserve<0:
        p.error('invalid resources')
    proc = psutil.Process()
    proc.cpu_affinity(proc.cpu_affinity()[:args.cpus])
    verify()
    names = list(PANELS) if args.family=='all' else [args.family]
    sealed = {name:prepare(args,name) for name in names}
    for name,state in sealed.items():
        if state:
            run(args,name,state)


if __name__=='__main__':
    main()
