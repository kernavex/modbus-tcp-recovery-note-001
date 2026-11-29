"""Construct indistinguishable Modbus response pairs and exhaustively check one seqlock model."""
import itertools,json,socket,struct,threading
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def age_decision(received,stamp,offset,eps,drift,elapsed,quant,budget=.2):
    midpoint=received-stamp+offset
    radius=eps+abs(drift)*elapsed+quant
    lo,hi=midpoint-radius,midpoint+radius
    if lo>budget or hi<0:return 'invalid',lo,hi
    if lo>=0 and hi<=budget:return 'valid',lo,hi
    return 'indeterminate',lo,hi
def frame(kind,w):
    epoch,seq,gen,offset,cache,value=w
    stamp=round((gen+offset)*1000)
    fields={'A':('>H',(value,)),'B':('>IH',(seq,value)),
            'C':('>QH',(stamp,value)),'D':('>IIQH',(epoch,seq,stamp,value))}
    fmt,args=fields[kind];return struct.pack(fmt,*args)
def recv_exact(s,n):
    data=b''
    while len(data)<n:
        v=s.recv(n-len(data))
        if not v:raise EOFError('truncated')
        data+=v
    return data
def exchange(payload):
    with socket.socket() as server:
        server.bind(('127.0.0.1',0));server.listen(1);port=server.getsockname()[1]
        def act():
            s,_=server.accept()
            with s:
                m=recv_exact(s,12)
                tid,proto,ln,unit,fc,base,qty=struct.unpack('>HHHBBHH',m)
                assert (proto,ln,unit,fc,base,qty)==(0,6,1,3,0,len(payload)//2)
                s.sendall(struct.pack('>HHHBBB',tid,0,len(payload)+3,1,3,len(payload))+payload)
        th=threading.Thread(target=act);th.start()
        with socket.create_connection(('127.0.0.1',port)) as cl:
            cl.sendall(struct.pack('>HHHBBHH',3,0,6,1,3,0,len(payload)//2));b=recv_exact(cl,len(payload)+9)
        th.join()
    return b.hex()
def atomic():
    result=[]
    for positions in itertools.combinations(range(8),4):
        write=iter(['odd','hi','lo','even']);read=iter(['v1','h','l','v2'])
        seq=hi=lo=0;values={};trace=[]
        for i in range(8):
            event=next(write) if i in positions else next(read)
            trace.append(event)
            if event=='odd':seq=1
            elif event=='even':seq=2
            elif event=='hi':hi=1
            elif event=='lo':lo=1
            else:values[event]={'v1':seq,'v2':seq,'h':hi,'l':lo}[event]
        accept=values['v1']==values['v2'] and values['v1']%2==0
        result.append(dict(order=trace,read=values,accept=accept,torn=values['h']!=values['l']))
    return result
def main():
    fresh=(2,7,9.95,0,9.99,31);old=(1,7,8.,0,9.99,31)
    cases=[('A','constant across updates',fresh,old),('B','same counter after reboot',fresh,old),
           ('C','unknown offset',fresh,(1,7,8.,1.95,9.99,31)),
           ('D','same boot, unknown offset',fresh,(2,7,8.,1.95,9.99,31)),
           ('D','known common clock, different generation',fresh,old)]
    rows=[]
    for cls,reason,x,y in cases:
        a,b=[exchange(frame(cls,v)) for v in [x,y]]
        rows.append(dict(device=cls,case=reason,worlds=[x,y],receiver=10,wire=[a,b],indistinguishable=a==b,
                         actual_ages=[10-x[2],10-y[2]]))
    ar=atomic();assert not any(v['accept'] and v['torn'] for v in ar) and any(v['torn'] for v in ar)
    out=dict(wire=rows,interleavings=ar,clock=[age_decision(10,t,0,.007,50e-6,60,.001) for t in (9.85,9.8,9.73)],
             wrap={'8bit':[255,0],'alternatives':['one increment modulo 256','reset to zero','257 increments modulo 256']},
             restamp={'source_generated':8,'cache_copied':9.99,'received':10,'apparent_age':.01,'true_age':2})
    (R/'raw/observability.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
