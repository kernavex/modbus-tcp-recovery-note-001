"""Every endpoint is created on loopback. No address/target argument."""
import argparse
import asyncio
import collections
import json
import multiprocessing
import random
import resource
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulator.device import REQUEST, SAMPLE, device_main, flush
from clients.policies import delay

now = time.monotonic

def consistent(sample, last, t):
    epoch,seq,ns,_ = sample
    return (0 <= t-ns/1e9 <= .2 and
            (last is None or epoch > last[0] or
             (epoch == last[0] and seq >= last[1] and ns >= last[2])))

async def trial(a, folder):
    rng = random.Random(a.seed)
    phase = rng.uniform(.015,.17)
    outage = a.duration if a.duration is not None else rng.uniform(.18,1.05)
    flap = [(rng.uniform(.07,.2), rng.uniform(.09,.25)) for _ in range(2)]
    folder.mkdir(parents=True)
    cfg = {**vars(a),"phase":phase,"outage":outage,"flap":flap}
    (folder/"config.json").write_text(json.dumps(cfg,indent=2))
    parent, child = multiprocessing.Pipe()
    process = multiprocessing.get_context("fork").Process(
        target=device_main,args=(child,str(folder),a.slots,a.service,a.seed,not a.light,1,a.lab_port))
    process.start()
    child.close()
    rows, tasks, ready, stable = [], [], set(), set()
    final_up = float("inf")
    budget_next = 0.
    port, _ = await asyncio.to_thread(parent.recv)

    def event(kind, i, *args):
        rows.append((now(),kind,i,*args))

    async def command(cmd):
        parent.send(cmd)
        if not await asyncio.to_thread(parent.poll,5):
            raise TimeoutError(f"device control timeout: {cmd}")
        return parent.recv()

    async def client(i):
        nonlocal budget_next
        rand = random.Random(a.seed*100003+71*i)
        writer = None
        tid, failures = 0,0
        last = None
        follow = collections.deque(maxlen=3)
        await asyncio.sleep(.00025*i)
        try:
            while True:
                try:
                    if not writer:
                        if a.policy == "adaptive" and failures:
                            due = max(now(),budget_next)
                            budget_next = due + 1/200
                            await asyncio.sleep(max(0,due-now()))
                        event("attempt",i)
                        r, writer = await asyncio.wait_for(asyncio.open_connection("127.0.0.1",port),.6)
                        peer = writer.get_extra_info("sockname")[1]
                        event("tcp",i,peer)
                    tid = (tid+1)%65536
                    if not a.light:
                        event("query",i,peer,tid)
                    writer.write(REQUEST.pack(tid,0,6,1,3,0,9))
                    await writer.drain()
                    async with asyncio.timeout(.6):
                        head = await r.readexactly(7)
                        tx,protocol,size,unit = struct.unpack(">HHHB",head)
                        if (tx,protocol,unit)!=(tid,0,1) or size not in (3,21):
                            raise ValueError("header")
                        payload = await r.readexactly(size-1)
                    if payload[:2]!=b"\x03\x12" or len(payload)!=20:
                        raise ValueError("pdu")
                    event("valid",i,peer,tid)
                    sample = SAMPLE.unpack(payload[2:])
                    if not consistent(sample,last,now()):
                        event("reject",i,peer,tid,*sample)
                        follow.clear()
                        stable.discard(i)
                        await asyncio.sleep(.15)
                        continue
                    event("publish",i,peer,tid,*sample)
                    last = sample
                    failures = 0
                    ready.add(i)
                    stamp = now()
                    if stamp >= final_up:
                        follow.append(stamp)
                        if len(follow)==3 and follow[-1]-follow[0]<=.5:
                            stable.add(i)
                    await asyncio.sleep(.15)
                except (OSError,EOFError,asyncio.IncompleteReadError,ValueError,TimeoutError) as exc:
                    event("fail",i,type(exc).__name__,getattr(exc,"errno",None))
                    follow.clear()
                    stable.discard(i)
                    if writer:
                        writer.close()
                        writer = None
                    failures += 1
                    pause = delay(a.policy,failures,rand)
                    if a.spread and failures==1:
                        pause += rand.uniform(0,.25)
                    event("sleep",i,pause)
                    await asyncio.sleep(pause)
        finally:
            if writer:
                writer.close()

    async def meter():
        prev, cpu = now(), time.process_time()
        while True:
            await asyncio.sleep(.1)
            t, used = now(),time.process_time()
            event("client_resource",-1,(used-cpu)/(t-prev),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,max(0,t-prev-.1))
            prev,cpu=t,used

    try:
        tasks = [asyncio.create_task(client(i)) for i in range(a.n)]+[asyncio.create_task(meter())]
        until = now()+18
        while len(ready)<a.n and now()<until:
            await asyncio.sleep(.02)
        if len(ready)<a.n:
            raise RuntimeError(f"warmup {len(ready)}/{a.n}")
        await asyncio.sleep(phase)
        down = await command("reset" if a.scenario=="reset" else "down")
        await asyncio.sleep(outage)
        if a.scenario == "flap":
            for on,off in flap:
                await command("up")
                await asyncio.sleep(on)
                await command("down")
                await asyncio.sleep(off)
        mode = {"delayed":"silent","exception":"exception","stale":"stale","restart":"restart","variable":"variable"}.get(a.scenario,"up")
        final_up = await command(mode)
        rows.append((final_up,"origin",-1))
        if mode in ("silent","exception","stale"):
            await asyncio.sleep(a.lag)
            await command("up")
        while len(stable)<a.n and now()-final_up<a.horizon:
            await asyncio.sleep(.015)
        cutoff = min(now(),final_up+a.horizon)
        rows.append((cutoff,"cutoff",-1))
        status = "complete" if len(stable)==a.n else "horizon"
        meta = dict(status=status, down=down,up=final_up,end=cutoff,stable=len(stable),port=port)
    except Exception as e:
        meta = dict(status="failed",error=repr(e),port=port)
        raise
    finally:
        for job in tasks:
            job.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        try:
            parent.send("stop")
        except (BrokenPipeError,EOFError):
            pass
        await asyncio.to_thread(process.join,8)
        if process.is_alive():
            process.terminate()
            process.join()
        parent.close()
        flush(folder/"client.jsonl.gz",rows)
        meta["server_exit"]=process.exitcode
        (folder/"meta.json").write_text(json.dumps(meta))
    return meta

def args():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True)
    p.add_argument("--lab-port",type=int,default=0)
    p.add_argument("--policy",default="f250",choices=["f250","f500","f1","f2","step","exp","cap","jitter","adaptive"])
    p.add_argument("--n",type=int,default=1,choices=[1,10,50,100,500,1000])
    p.add_argument("--seed",type=int,default=11)
    p.add_argument("--scenario",choices=["clean","reset","delayed","exception","restart","stale","variable","flap"],default="clean")
    p.add_argument("--duration",type=float)
    p.add_argument("--lag",type=float,default=1.2)
    p.add_argument("--slots",type=int,default=1536)
    p.add_argument("--service",type=float,default=0.)
    # Retain the historical config field for ordinary loopback trials.
    p.set_defaults(packet=None)
    p.add_argument("--horizon",type=float,default=10)
    p.add_argument("--spread",action="store_true")
    p.add_argument("--light",action="store_true")
    return p.parse_args()

if __name__=="__main__":
    options=args()
    print(json.dumps(asyncio.run(trial(options,Path(options.out)))),flush=True)
