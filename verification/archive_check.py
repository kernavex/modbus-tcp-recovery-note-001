import collections,csv,json,sys
from pathlib import Path
from causal import check,read
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'revision/src'))
from verify_more import inspect
out=R/'research-program'
rows=[];mutations={}
for f in sorted((R/'revision/raw/cohorts').iterdir()):
    m=json.loads((f/'meta.json').read_text())
    if m['status']!='EXECUTED':continue
    cfg=json.loads((f/'config.json').read_text());cl=read(f/'client.gz');dev=read(f/'device.gz');r=check(cl,dev,new=False)
    rows.append(dict(run=f.name,**r))
    if mutations or cfg['bits']!='001':continue
    j=next(j for j,x in enumerate(cl) if x[1]=='publish')
    p=cl[j];tcp=next(x for x in reversed(cl[:j]) if x[1]=='tcp' and x[2]==p[2]);port=tcp[4]
    rr=next(x for x in dev if x[1]=='reply' and x[2:4]==[port,p[3]])
    req=next(x for x in dev if x[1]=='request' and x[2:4]==[port,p[3]])
    def test(name,c,d):
        mutations[name]=dict(old=inspect(c,d,cfg['n'],50,False,m['down']),new=check(c,d,new=False)['defects'])
    test('missing_request',cl,[x for x in dev if x is not req])
    test('duplicate_publication',cl[:j]+[p]+cl[j:],dev)
    test('future_reply',cl,sorted([([p[0]+.01,*rr[1:]] if x is rr else x) for x in dev],key=lambda x:x[0]))
    test('reply_order',cl,list(reversed(dev)))
(out/'archive-witness.json').write_text(json.dumps(dict(runs=rows,mutations=mutations)))
print(len(rows),sum(x['publications'] for x in rows),collections.Counter(k for x in rows for k in x['defects']),mutations)
