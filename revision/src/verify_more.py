"""Independent source, budget and ledger consistency checks with explicit seeded defects."""
from collections import Counter
from pathlib import Path
import json,math,random
from archive_audit import entries
from observability import age_decision,atomic
R=Path(__file__).resolve().parents[1]
def inspect(client,device,n,budget,paced,down):
    errors=Counter()
    truth={tuple(x[2:]) for x in device if x[1]=='truth'};ids=set()
    starts=sorted((x[4],x[5]) for x in client if x[1]=='start' and x[4]>=down)
    for a,b in starts:
        if b<a:errors['reversed_syscall']+=1
    if paced:
        for (_,previous),(current,_) in zip(starts,starts[1:]):
            if current+2e-8<previous+1/budget:errors['pace']+=1
    # Same FC03 snapshot bytes and TID on server and client; separate live connection by (client id, peer).
    replies={(x[2],x[3],x[4]) for x in device if x[1]=='reply'}
    import struct
    peers={}
    for x in client:
        if x[1]=='tcp':peers[x[2]]=x[4]
        if x[1]!='publish':continue
        ids.add(x[2]);v=tuple(x[4:])
        if v not in truth:errors['no_truth']+=1
        if x[0]-v[2]/1e9>.2 or x[0]<v[2]/1e9:errors['age']+=1
        packed=(b'\x03\x12'+struct.pack('>IIQH',*v)).hex()
        if (peers.get(x[2]),x[3],packed) not in replies:errors['no_reply']+=1
    if len(ids)!=n:errors['missing_client']+=1
    return dict(errors)
def main():
    full=[];sentinels={}
    for f in sorted((R/'raw/cohorts').iterdir()):
        if not (f/'meta.json').exists():continue
        m=json.loads((f/'meta.json').read_text());c=json.loads((f/'config.json').read_text())
        if m['status']!='EXECUTED':continue
        cl=entries(f/'client.gz');dv=entries(f/'device.gz')
        paced=c['bits'][2]=='1' and not c.get('local') and c.get('limiter','paced')=='paced'
        err=inspect(cl,dv,c['n'],c.get('budget',50),paced,m['down'])
        full.append(dict(run=f.name,errors=err))
        if not sentinels and c['bits']=='001' and not c.get('sham'):
            p=next(x for x in cl if x[1]=='publish')
            corrupt=[list(x) for x in cl];v=next(x for x in corrupt if x[1]=='publish');v[-1]+=1
            sentinels['corrupt']=inspect(corrupt,dv,c['n'],50,False,m['down'])
            missing=[x for x in cl if not(x[1]=='publish' and x[2]==p[2])]
            sentinels['missing']=inspect(missing,dv,c['n'],50,False,m['down'])
            r=next(x for x in cl if x[1]=='start' and x[4]>m['down'])
            sentinels['duplicate_start']=inspect(cl+[r],dv,c['n'],50,True,m['down'])
            old=[list(x) for x in cl];v=next(x for x in old if x[1]=='publish');v[0]=v[6]/1e9+.3
            sentinels['expired']=inspect(old,dv,c['n'],50,False,m['down'])
    (R/'data/verifier.json').write_text(json.dumps(dict(runs=full,mutants=sentinels)))
if __name__=='__main__':main()
