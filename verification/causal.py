"""Independent offline witness checker; never imports the fixture or its age classifier."""
import collections,gzip,json,struct
from pathlib import Path
def read(p):
    with gzip.open(p,'rt') as f:return [json.loads(l) for l in f]
def check(cl,dev,age=.2,new=True,counts=None,source_binding=True,uncertain=None):
    defects=collections.Counter(); pub=0; unmatched=0
    for label,rows in [('client',cl),('device',dev)]:
        if any(a[0]>b[0] for a,b in zip(rows,rows[1:])):defects['order_'+label]+=1
    if counts and counts!=(len(cl),len(dev)):defects['incomplete']+=1
    truth={}; origins=collections.defaultdict(list); epochs={}; requests=collections.defaultdict(list); replies=collections.defaultdict(list); current={};duplicates=set()
    for j,(t,k,*v) in enumerate(dev):
        if k=='truth':
            key=tuple(v);truth[key]=t;epochs[v[0]]=min(t,epochs.get(v[0],t))
            continue
        if k=='origin':
            origins[v[1]].append((v[0],t,j));continue
        if k=='accept':
            ident=v[1] if new else j
            if new and ident in duplicates:defects['reused_connection_id']+=1
            duplicates.add(ident);current[v[0]]=ident
        if k in ('request','emit','reply'):
            peer,tid=v[:2];cid=current.get(peer)
            if (k=='request' and new) or k=='emit':
                if v[2]!=cid:defects['wrong_server_incarnation']+=1
            key=(peer,tid)
            if k=='request':requests[key].append((j,t,cid,v[3] if new else 0))
            if k==('emit' if new else 'reply'):replies[key].append((j,t,cid,v[-1]))
        if k=='closed' and current.get(v[0])==v[1]:del current[v[0]]
    con={};wrote={};recv={};validated={}; usedq=set();usedr=set();last_version={}; client_to_server={}; server_to_client={}
    for row in cl:
        t,k,*v=row
        if k in ('cmeter','reserve','start'):continue
        if not v:continue
        i=v[0]
        if k=='tcp':
            con[i]=(v[1],v[2],t);wrote.pop(i,None);recv.pop(i,None);validated.pop(i,None)
        if k=='failure':
            con.pop(i,None);wrote.pop(i,None);recv.pop(i,None);validated.pop(i,None)
        if k=='send':
            if i not in con or con[i][0]!=v[1]:defects['send_without_socket']+=1
            wrote[i]=(v[1],v[2],v[3],t);recv.pop(i,None);validated.pop(i,None)
        if k=='rx':
            if i not in wrote or wrote[i][:2]!=tuple(v[1:3]) or i in recv:defects['rx_without_one_send']+=1
            recv[i]=(v[1],v[2],v[3],t)
        if k=='valid':
            if new and (i not in recv or recv[i][1]!=v[1] or recv[i][3]>t):defects['validation_without_received_reply']+=1
            if i in validated and new:defects['duplicate_validation']+=1
            validated[i]=(v[1],t)
        if k=='invalid':validated.pop(i,None)
        if k!='publish':continue
        pub+=1;tid=v[1];sample=tuple(v[2:]);body=(b'\x03\x12'+struct.pack('>IIQH',*sample)).hex()
        # Ages in ns avoid floating inequality at the exact TTL.
        elapsed=round(t*1e9)-sample[2];budget=round(age*1e9)
        if not (0<=elapsed and (elapsed<budget if new else elapsed<=budget)):defects['age']+=1
        if truth.get(sample,float('inf'))>t:defects['absent_prior_truth']+=1
        if any(ep>sample[0] and ts<=t for ep,ts in epochs.items()):defects['old_epoch']+=1
        if sample[:2]<last_version.get(i,sample[:2]):defects['sequence']+=1
        last_version[i]=sample[:2]
        valid=validated.pop(i,None)
        if valid is None or valid[0]!=tid or valid[1]>t:defects['missing_validation']+=1
        if i not in con:defects['missing_connection']+=1;continue
        attempt,peer,opened=con[i];lo=opened;hi=t;address=0
        if new:
            sent=wrote.pop(i,None);got=recv.pop(i,None)
            if sent is None or got is None or sent[:2]!=(attempt,tid) or got[:3]!=(attempt,tid,body):
                defects['local_exchange']+=1;continue
            address=sent[2];lo=sent[3];hi=got[3]
            if not opened<=lo<=hi<=t:defects['local_time']+=1
            if source_binding:
                records=origins.get(sample[1],[])
                if len(records)!=1 or records[0][0]!=address:defects['source_channel']+=1
        key=(peer,tid)
        paths=[(q[0],r[0]) for q in requests[key] if lo<=q[1]<=hi and q[3]==address for r in replies[key]
               if q[0]<r[0] and q[1]<=r[1]<=hi and q[2]==r[2] and r[3]==body and truth.get(sample,float('inf'))<=r[1]
               and (not new or not source_binding or (len(records)==1 and records[0][0]==address
                    and truth.get(sample,float('inf'))<=records[0][1]<=r[1] and records[0][2]<r[0]))]
        if len(paths)!=1:
            unmatched+=1;defects['no_unique_causal_path']+=1
            if uncertain is not None:
                later=[r[1]-t for r in replies[key] if r[3]==body and r[1]>t]
                uncertain.append((i,t, min(later) if later else None))
        else:
            q,r=paths[0]
            if new:
                # The same local socket incarnation must map to exactly one server
                # incarnation, and vice versa. TCP accept may precede or follow
                # client connect completion; do not impose an invalid ordering.
                client_id=(i,attempt,peer,opened)
                server_id=dev[q][4]
                if (client_to_server.get(client_id,server_id)!=server_id or
                    server_to_client.get(server_id,client_id)!=client_id):
                    defects['connection_binding']+=1
                client_to_server.setdefault(client_id,server_id)
                server_to_client.setdefault(server_id,client_id)
            if q in usedq or r in usedr:defects['event_consumed_twice']+=1
            usedq.add(q);usedr.add(r)
    return dict(publications=pub,unmatched=unmatched,defects=dict(defects))
