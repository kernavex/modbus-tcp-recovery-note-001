"""Reconstruct milestones from immutable raw rows, with an interval intersection independent of the original reducer."""
import bisect,collections,csv,gzip,json,math
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[2]
REV=ROOT/'revision'
def entries(path):
    with gzip.open(path,'rt') as f:return [json.loads(s) for s in f]
def union(parts):
    ans=[]
    for lo,hi in sorted(parts):
        if hi<=lo:continue
        if ans and lo<=ans[-1][1]:ans[-1]=(ans[-1][0],max(ans[-1][1],hi))
        else:ans.append((lo,hi))
    return ans
def intersections(intervals,n,span=.5):
    changes=collections.Counter()
    for periods in intervals:
        for a,b in union(periods):changes[a]+=1;changes[b]-=1
    start=None;live=0;allperiods=[]
    for t,v in sorted(changes.items()):
        before=live;live+=v
        if before<n and live==n:start=t
        if before==n and live<n:allperiods.append((start,t))
    return (next((a for a,b in allperiods),None),next((a+span for a,b in allperiods if b-a>=span),None),sum(b-a for a,b in allperiods))
def peak(ts,w=1):
    ts=np.sort(ts)
    return int(np.max(np.arange(1,len(ts)+1)-np.searchsorted(ts,ts-w,side='right'))) if len(ts) else 0
def audit():
    people=[];groups=[];fails=[]
    for f in sorted((ROOT/'evidence/raw-logs').iterdir()):
        cfg=json.loads((f/'config.json').read_text())
        if not (f/'meta.json').is_file():fails.append(f.name);continue
        m=json.loads((f/'meta.json').read_text());u,e,d=m['up'],m['end'],m['down']
        dev=entries(f/'device.jsonl.gz');cl=entries(f/'client.jsonl.gz')
        truth={tuple(r[2:]) for r in dev if r[1]=='truth'}
        epochs={}
        for a,b,ns,value in sorted(truth):epochs.setdefault(a,ns/1e9)
        incoming=collections.defaultdict(list)
        for r in cl:
            if 0<=r[2]<cfg['n'] and r[0]<=e:incoming[r[2]].append(r)
        turns=[];ivals=[];ages=[]
        for i in range(cfg['n']):
            chunk=sorted(incoming[i],key=lambda r:r[0]);first={};history=[];validperiod=[];last=None
            for r in chunk:
                t,k=r[:2]
                if t<u:continue
                if k in ('tcp','valid'):first.setdefault(k,t-u)
                if k in ('reject','fail'):history.clear()
                if k!='publish':continue
                sample=tuple(r[5:]);ep,seq,ns,value=sample;generation=ns/1e9
                limit=min(generation+.2,epochs.get(ep+1,float('inf')))
                if sample not in truth or not generation<=t<=limit or (last and (ep,seq)<last):
                    history.clear();continue
                last=(ep,seq);history.append(t);first.setdefault('fresh',t-u)
                if len(history)>=3 and history[-1]-history[-3]<=.5:first.setdefault('stable',t-u)
                validperiod.append((t-u,min(limit,e)-u));ages.append(t-generation)
            people.append([f.name,i,*[first.get(k) for k in ('tcp','valid','fresh','stable')]])
            ivals.append(validperiod)
            if 'fresh' in first:turns.append(first['fresh'])
        co,sus,coverage=intersections(ivals,cfg['n'])
        labels=cfg['policy']+('+phase' if cfg['spread'] else '')
        groups.append(dict(run=f.name,stage=f.name.split('-')[0],seed=cfg['seed'],policy=labels,n=cfg['n'],
                      first=max(turns) if len(turns)==cfg['n'] else None,concurrent=co,sustained=sus,
                      concurrent_seconds=coverage,followup=e-u,peak=peak([r[0] for r in cl if r[1]=='attempt' and d<=r[0]<=e]),
                      age_max=max(ages,default=None)))
    cp=pd.DataFrame(people,columns=['run','client','ttfc','ttfmr','ttfr','ttsr'])
    gp=pd.DataFrame(groups)
    cp.to_csv(REV/'data/legacy-client.csv.gz',index=False);gp.to_csv(REV/'data/legacy-group.csv',index=False)
    old=pd.read_csv(ROOT/'datasets/clients.csv.gz')
    merged=cp.merge(old,on=['run','client'],suffixes=('_new','_old'),validate='one_to_one')
    def same(x,y):
        return int((~np.isclose(x,y,atol=2e-9,rtol=0,equal_nan=True)).sum())
    results={k:same(merged[k+'_new'],merged[k+'_old']) for k in ('ttfc','ttfmr','ttfr','ttsr')}
    oldg=gp.merge(pd.read_csv(ROOT/'datasets/groups.csv')[['run','all_fresh','peak1']],on='run',validate='one_to_one')
    results.update(first=same(oldg['first'],oldg.all_fresh),peak=same(oldg.peak,oldg.peak1),people=len(cp),groups=len(gp),failed=fails)
    pairs=gp[gp.stage=='confirm'].pivot(index='seed',columns='policy',values='first').dropna()
    results['pairs']=len(pairs);results['paired_mean']=(pairs.f2-pairs.f250).mean()
    res=gp[(gp.stage=='recheck')|((gp.stage=='confirm')&~gp.run.str.startswith('confirm-041'))].pivot(index='seed',columns='policy',values='first')
    results['wave_replacement']=(res.f2-res.f250).mean()
    (REV/'data/archive-check.json').write_text(json.dumps(results,indent=2));print(results)
if __name__=='__main__':audit()
