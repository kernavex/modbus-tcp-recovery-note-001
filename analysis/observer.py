"""Cross-check application events against captured socket bytes in the two processes."""
import gzip,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(folder):
    meta=json.loads((folder/"trial/meta.json").read_text())
    port,up=meta["port"],meta["up"]
    trace=[]
    for line in (folder/"socket-bytes.txt").read_text().splitlines():
        stamp,pid,src,dst,op,data=line.split()
        trace.append((float(stamp),int(pid),int(src),int(dst),op,bytes.fromhex(data)))
    trace.sort()
    # Single outstanding small reads. This fixture includes complete ADUs in a socket call.
    # Do not assume this framing for other captures; a stream reassembler is then required.
    rq=[r for r in trace if r[3]==port and r[4]=="send" and len(r[5])==12 and r[0]>=up]
    rs=[r for r in trace if r[2]==port and r[4]=="send" and len(r[5])==27 and r[0]>=up]
    events=[json.loads(s) for s in gzip.open(folder/"trial/client.jsonl.gz","rt")]
    device=[json.loads(s) for s in gzip.open(folder/"trial/device.jsonl.gz","rt")]
    truth={tuple(e[2:]) for e in device if e[1]=="truth"}
    first_tcp=next(e for e in events if e[1]=="tcp" and e[0]>=up)
    pub=next(e for e in events if e[1]=="publish" and e[0]>=up)
    data=rs[0][5];peer=rs[0][3];tid=int.from_bytes(data[:2],"big")
    assert any(r[2]==peer and r[5][:2]==data[:2] for r in rq)
    assert any(r[4]=="recv" and r[2]==peer and r[5]==data for r in trace)
    assert any(r[2]==port and r[4]=="recv" and r[5]==rq[0][5] and r[3]==rq[0][2] for r in trace)
    assert pub[3:5]==[peer,tid] and tuple(pub[5:])==struct.unpack(">IIQH",data[9:]) and tuple(pub[5:]) in truth
    return dict(first_tcp_s=first_tcp[0]-up,first_observed_request_s=rq[0][0]-up,
                first_observed_reply_s=rs[0][0]-up,first_good_s=pub[0]-up,
                peer=peer,tid=tid,observed_gap_s=rs[0][0]-rq[0][0],tcp_to_good_s=pub[0]-first_tcp[0],
                bytes_at_socket_boundary=True,raw_ip_capture=False)
if __name__=="__main__":
    dest=ROOT/"evidence/network-captures/readiness"
    out=verify(dest)
    (ROOT/"datasets/observer.json").write_text(json.dumps(out,indent=2))
    print(out)
