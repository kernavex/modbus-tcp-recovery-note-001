import json,sys,pandas as pd
from causal import *
R=Path(__file__).resolve().parents[1];rows=[];flags=[]
for f in sorted((R/'revision/raw/cohorts').iterdir()):
    m=json.loads((f/'meta.json').read_text())
    if m['status']!='EXECUTED':continue
    cfg=json.loads((f/'config.json').read_text());cl=read(f/'client.gz');u=[]
    check(cl,read(f/'device.gz'),new=False,uncertain=u)
    flags.extend((f.name,*t) for t in u)
    if cfg['stage']!='holdout':continue
    amb={(i,t) for i,t,d in u}
    earliest={};strict={}
    for t,k,i,*v in cl:
        if k!='publish' or not m['up']<=t<m['end']:continue
        earliest.setdefault(i,t)
        if (i,t) not in amb:strict.setdefault(i,t)
    def group(q):return max(q.values())-m['up'] if len(q)==cfg['n'] else m['end']-m['up']
    rows.append(dict(run=f.name,seed=cfg['seed'],bits=cfg['bits'],lower=group(earliest),upper=group(strict),ambiguous=len(u)))
pd.DataFrame(rows).to_csv(R/'research-program/archived-endpoint-bounds.csv',index=False)
pd.DataFrame(flags,columns=['run','client','publication_t','later_matching_reply_delta']).to_csv(R/'research-program/ambiguous-links.csv',index=False)
