"""Finite observer model. The timestamp is integer ticks in the source clock."""
from itertools import product
from pathlib import Path
import json,struct
R=Path(__file__).resolve().parents[1]
def decide(now,stamp,correction,uncertainty,ttl,contract=True):
    if not contract:return 'UNKNOWN'
    low=now-stamp+correction-uncertainty;high=now-stamp+correction+uncertainty
    if high<0:return 'UNKNOWN'
    if low>=ttl:return 'STALE'
    if max(0,low)<ttl and high<ttl:return 'FRESH'
    return 'UNKNOWN'
def response(cls,t,i,world):
    # Same query TID at each step in both worlds. Only the source clock and origin differ.
    offset=0 if world==0 else 9
    gen=t-1-offset;stamp=gen+offset
    words={'A':[31],'B':[i%4,31],'C':[stamp,31],'D':[7,i%4,stamp,31]}[cls]
    payload=struct.pack('>'+'H'*len(words),*words)
    return (struct.pack('>HHHBBB',i%2,0,len(payload)+3,1,3,len(payload))+payload).hex(),t-gen
def main():
    pairs={}
    for cls in 'ABCD':
        worlds=[[response(cls,t,j,w) for j,t in enumerate(range(20,27))] for w in (0,1)]
        assert [x[0] for x in worlds[0]]==[x[0] for x in worlds[1]]
        assert all(a<5 for _,a in worlds[0]) and all(a>=5 for _,a in worlds[1])
        pairs[cls]=worlds
    checks=0
    for now,stamp,offset,rad,ttl in product(range(7),range(7),range(-3,4),range(4),range(1,5)):
        ages={now-stamp+z for z in range(offset-rad,offset+rad+1) if now-stamp+z>=0}
        oracle='UNKNOWN' if not ages else ('FRESH' if all(x<ttl for x in ages) else 'STALE' if all(x>=ttl for x in ages) else 'UNKNOWN')
        assert decide(now,stamp,offset,rad,ttl)==oracle;checks+=1
    out=dict(history=pairs,age_states=checks,ttl_semantics='strictly younger; physical ages nonnegative',constant_signal=31)
    (R/'research-program/history-model.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
