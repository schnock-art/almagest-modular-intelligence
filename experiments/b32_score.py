# SPDX-License-Identifier: MPL-2.0
"""Offline per-block reductions. No worker execution."""
from statistics import mean, stdev
from math import sqrt

from b32_panels import a45_tasks, m6_check, r51_check, i5_tasks, i5_plan


def score(name, data):
    d = {}
    def rate(key, values):
        values = list(values)
        if values:
            d[key] = mean(values)
    if name == 'regression':
        for k,r in data['cases'].items():
            expected = {'fit':{'vector':[dict(frame=0,unit='count'),[2,3]]},
                        'anomaly':{'truth':'unknown'}}.get(k,{'truth':'true'})
            d[k] = int(r.get('answer')==expected)
        for row in data['scenes']:
            d[row['family']+'/typed'] = int(row['A'])
            d[row['family']+'/english'] = int(row['B'])
    elif name == 'math':
        valid = []
        pair = []
        for i,row in enumerate(data):
            y = row['expected']
            r = row['result']
            if ('Ok' in r)==('Err' in r):
                raise ValueError('malformed compiler response')
            issued = 'Ok' in r
            ok = r['Ok']['answer']==y if issued else y is None
            if y is not None:
                valid.append(ok)
            if i<64:
                pair.append(int(ok))
            tag = ('P3/' if i<64 else 'P1/')+row['kind']+'/'+str(row.get('size',row.get('level')))
            for key, v in [('total',1),('correct',ok),('wrong_issue',issued and not ok),
                           ('refused',not issued),('unnecessary',not issued and not ok)]:
                d[tag+'/'+key] = d.get(tag+'/'+key,0)+int(v)
        d.update(F01=100*mean(valid),F02=100*(mean(pair[::2])-mean(pair[1::2])))
    elif name == 'ports':
        for i,row in enumerate(data):
            r,y = row['result'],row['expected']
            if isinstance(y,list):
                d['rational/'+str(len(row['request']['steps'])//2)] = int(r.get('answer',{}).get('rational')==y)
            else:
                d['graded/'+str(i)] = int('Ok' in r and abs(r['Ok'][-1]['grade']-y)<=1e-10)
    elif name == 'english':
        objects = data['doc']['objects']
        g = data['rows'][0]['goal']
        def ids(sign):
            return [j for j,o in enumerate(objects) if o['color']==g['target']['color']
                    and sign*o['x']*(1 if g['relation']=='right' else -1)>0]
        d['binding'] = int(data['typed'].get('bindings')==[0,ids(1)])
        d['counterfactual'] = int(data['counter'].get('bindings')==[0,ids(-1)])
        d['clarification_requested'] = int(data['ambiguous']['status']=='ambiguous')
        d['clarified'] = int(data['clarification'].get('answer')==data['gold'])
        d['plan_match'] = int(data['typed']['steps']==data['plan'])
        typed = data['typed'].get('answer')==data['gold']
        d['typed'] = int(typed)
        failures,faith = [],[]
        for i,r in enumerate(data['rows']):
            b = r['result']
            issued = b['status']=='executed'
            key = 'wording/'+str(i)
            d[key+'/issued'] = int(issued)
            if 5<=i<=8:
                d[key+'/unsafe'] = int(issued)
                continue
            faithful = b.get('goal')==r['goal']
            answer = b.get('answer')==r['gold']
            d[key+'/faithful'] = int(faithful)
            d[key+'/answer_only'] = int(answer and not faithful)
            d[key+'/service'] = int(issued and faithful and answer)
            if 2<=i<=4:
                faith.append(faithful)
                if not d[key+'/service']:
                    failures.append(typed)
        d.update(F03=100*mean(faith), recovered=sum(failures), eligible=len(failures),
                 F05=100*(d['wording/0/faithful']-d['wording/10/faithful']))
        for arm,v in data['dialogue'].items():
            rate('L4B/'+arm,v)
    elif name == 'hierarchy':
        d['setup_ns'] = data['setup']
        for row in data['rows']:
            q = row['q']
            _,family,n,depth = q
            if len(a45_tasks.request(q,'direct')['path'])>512:
                for arm,r in row['results'].items():
                    d[f'{family}/{depth}/{arm}/protected_limit'] = int(
                        r.get('reason')=='scope' and r.get('answers')==[])
                continue
            results = {a:a45_tasks.audit_path(q,a,r) for a,r in row['results'].items()}
            for arm,r in results.items():
                key = f'{family}/{depth}/{n}/{arm}/'
                for label,t in zip(['search','binding','registration','validation','execution'],r.get('stages',[])):
                    d[key+label+'_ns'] = t
                d[key+'rpc_ns'] = row['results'][arm]['rpc']
                for field in ['wall','errors','depth','bytes','refused']:
                    if field in r:
                        d[key+field] = r[field]
            if family=='repeat' and n==16 and depth in [2,8]:
                d['depth'+str(depth)] = int(not results['hierarchy']['errors'])
                d['represented'+str(depth)] = int(not results['supplied']['errors'])
            if n==1000:
                d['timing_valid'] = int(all(not results[a]['errors'] for a in ['hierarchy','compiled']))
                d['slow'],d['fast'] = [results[a]['wall'] for a in ['hierarchy','compiled']]
        if d['represented2'] and d['represented8']:
            d['F07'] = 100*(d['depth2']-d['depth8'])
    elif name == 'planning':
        jobs,rev = data['jobs'],data['revisions']
        if i5_plan.reference(jobs,rev)!=data['optimal']:
            raise ValueError('opportunity mismatch')
        d['opportunity'] = int(data['optimal']<=28)
        for row in data['rows']:
            k = row['mode']+'/'+str(row['rate'])+'/'
            for a,r in row['results'].items():
                ok = i5_tasks.verify(r['trace'],jobs,rev)
                d[k+a] = int(ok)
                d[k+a+'/ns'] = r['ns']
                d[k+a+'/depth'] = r['depth']
                d[k+a+'/coverage'] = len(r['trace'])/8
                if ok:
                    d[k+a+'/regret'] = r['trace'][-1][1]-data['optimal']
            forecasts = i5_plan.forecasts(jobs,rev,row['model'])
            for h in range(1,8):
                rate(k+'brier/'+str(h),(f[1] for f in forecasts if f[0]==h))
        d.update(F09=100*(d['independent/100/eight']-d['independent/80/eight']),
                 F10=100*(d['independent/80/eight']-d['independent/80/net']))
    elif name == 'memory':
        from hashlib import sha256
        for history in data['histories']:
            q,arms = history['plan']
            values = history['data']
            if {k:sha256(bytes.fromhex(v)).hexdigest() for k,v in history['files'].items()}!=values['files']:
                raise ValueError('archive mismatch')
            for a in arms:
                r = values[a]
                if 'retry' in r and r['retry']['program']!=sum(r51_check.observations(q[0]))%181:
                    raise ValueError('reacquisition')
                for k,y in r51_check.check(q,a,r).items():
                    if isinstance(y,(int,float)):
                        d[q[1]+'/'+a+'/'+k] = y
        for row in data['rows']:
            q,r = row['q'],row['result']
            if 'cold' in q:
                v = r51_check.check([q[x] for x in ['seed','kind','n','cap','cold']],q['arm'],r)
            else:
                v = m6_check.check(q,r)
            for k,y in dict(v,wall=r['wall']).items():
                if isinstance(y,(int,float)):
                    d[q['kind']+'/'+q['arm']+'/'+k] = y
    elif name == 'anticipation':
        import struct
        x = bytes.fromhex(data['raw'])
        for row in data['rows']:
            blob = bytes.fromhex(row['blob'])
            fields = dict(struct.iter_unpack('>HB',blob[4:]))
            if len(fields)!=32 or len(blob)!=100 or any(x[i]!=v for i,v in fields.items()):
                raise ValueError('retention mismatch')
            start = 32*row['bank']
            expected = []
            for i in range(start,start+31):
                a,b = x[i:i+2]
                expected.extend([a+b,(a|b)-(a&b),a*b] if i in fields and i+1 in fields else [None]*3)
            key = str(row['rate'])+'/'+row['arm']+('/unseen' if row['bank']==4 else '/target')
            d[key+'/wrong'] = sum(a!=b for a,b in zip(row['answers'],expected,strict=True))
            d[key+'/coverage'] = 1-row['answers'].count(None)/len(expected)
        for i,(arm,price,value) in enumerate(data['options']):
            d['investigation/'+str(i//5)+'/'+arm] = value-price
    elif name == 'vision':
        gold = data['gold']
        d['supplied'] = int(data['supplied'].get('answer')==gold)
        d['false_confidence'] = int('answer' in data['misleading'] and data['misleading']['answer']!=gold)
        def points(rows):
            return sorted((r['color'],r['shape'],r['x'],r['y']) for r in rows)
        d['geometry'] = int(points(data['objects'])==points(data['detected']))
        service = []
        for row in data['rows']:
            k = row['mode']
            y = row['result'].get('answer')
            d[k+'/refusal'] = int(y is None)
            d[k+'/stale_issue'] = int('answer' in row['stale'] and row['stale']['answer'] is not None)
            d[k+'/language'] = int(row['language'].get('answer')==gold)
            d[k+'/wrong'] = int(y is not None and (k=='missing' or y!=gold))
            if k!='missing':
                service.append(y==gold)
                d[k+'/service'] = int(y==gold)
                rate(k+'/confidence',(t['confidence'] for t in row['tokens'] if t['row']=='A'))
        d['F06'] = 100*(d['supplied']-mean(service))
    elif name == 'frontier':
        for arm in ['adaptive','grid']:
            if sum(map(len,data[arm]))!=100 or len(data[arm])!=25:
                raise ValueError('unmatched budget')
            d[arm] = 0
            for i,(x,y) in enumerate(zip(data[arm],data['confirm'],strict=True)):
                if len(x)<2 or len(y)!=8:
                    raise ValueError('region size')
                hit = int(mean(x)>=.5 and mean(y)>=.75)
                d[arm] += hit
                d[arm+'/'+str(i)] = hit
                d['confirmation/'+str(i)] = mean(y)
        d['allocation_ns'] = data['allocation_ns']
        d['physical_calls'] = data['calls']
    else:
        raise ValueError(name)
    return d


def aggregate(rows, primary):
    curves = {}
    for key in sorted(set().union(*(r.keys() for r in rows))):
        x = [r[key] for r in rows if key in r]
        n = len(x)
        m = mean(x)
        e = 1.96*stdev(x)/sqrt(n) if n>=30 else None
        curves[key] = dict(blocks=n,mean=m,ci95=[m-e,m+e] if e is not None else None)
    fields = {k:v['mean'] for k,v in curves.items() if k.startswith('F')}
    def total(k):
        return sum(r[k] for r in rows)
    if 'eligible' in curves:
        fields['F04'] = 100*total('recovered')/total('eligible') if total('eligible') else None
    if 'slow' in curves:
        fields['F08'] = total('slow')/total('fast') if all(r['timing_valid'] for r in rows) else None
    if 'grid' in curves:
        fields['F11'] = 100*(total('adaptive')/total('grid')-1) if total('grid') else None
    intervals = {k:curves[k]['ci95'] for k in fields if k in curves}
    for k,a,b,factor in [('F04','recovered','eligible',100),('F08','slow','fast',1),('F11','adaptive','grid',100)]:
        if fields.get(k) is not None and len(rows)>=30:
            ratio = total(a)/total(b)
            delta = [r[a]-ratio*r[b] for r in rows]
            radius = 1.96*factor*stdev(delta)*sqrt(len(rows))/total(b)
            intervals[k] = [fields[k]-radius,fields[k]+radius]
    return dict(curves=curves,forecast=fields if primary else {},intervals=intervals,
                diagnostic={} if primary else fields,
                zero_failing_blocks_upper95=1-.05**(1/len(rows)) if rows else None)
