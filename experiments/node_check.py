"""Use --runtime for locked Node-RED; default tests only the actual JS function body."""
import argparse,asyncio,json,multiprocessing,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulator.device import device_main
from experiments.run import ROOT,now
async def run(folder,runtime):
    folder.mkdir(parents=True)
    p,c=multiprocessing.Pipe()
    server=multiprocessing.get_context("fork").Process(target=device_main,args=(c,str(folder),32,0,982,True))
    server.start();c.close()
    port,_=p.recv()
    nr=ROOT/"node-red"
    cmd=["node",str(nr/"standalone.cjs")]
    if runtime:
        cmd=["node",str(nr/"node_modules/node-red/red.js"),"--settings",str(nr/"settings.cjs"),"--userDir",str(folder/"nr"),"--port","18880",str(nr/"flows.json")]
    process=await asyncio.create_subprocess_exec(*cmd,env={**os.environ,"KV_PORT":str(port)},stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
    events=[]
    async def collect():
        with (folder/"node.log").open("wb") as f:
            while line:=await process.stdout.readline():
                f.write(line)
                if b"KVJSON " in line:
                    events.append(json.loads(line.split(b"KVJSON ",1)[1]))
    logger=asyncio.create_task(collect())
    def gate(cmd):
        p.send(cmd);return p.recv()
    try:
        for _ in range(100):
            if any(e["kind"]=="good" for e in events):break
            await asyncio.sleep(.1)
        assert events and events[-1]["kind"]=="good","warmup failed"
        down=gate("down");await asyncio.sleep(.72)
        up=gate("stale");await asyncio.sleep(1.1)
        usable=gate("up");await asyncio.sleep(.8)
    finally:
        if process.returncode is None: process.terminate()
        await process.wait();await logger
        p.send("stop");server.join();p.close()
    # Explicitly emulate a downstream dashboard that declares recovery on connect.
    dashboard=[{"status":"RECOVERED","t":e["t"]} for e in events if e["kind"]=="tcp" and e["t"]>=up]
    good=next(e["t"] for e in events if e["kind"]=="good" and e["t"]>=usable)
    result=dict(runtime=runtime,down=down,up=up,ready=usable,first_good=good,dashboard_replay=dashboard,
                rejected=sum(e["kind"]=="reject" for e in events),bad_publications=sum(e["kind"]=="good" and down<e["t"]<usable for e in events))
    (folder/"check.json").write_text(json.dumps(result,indent=2))
    assert result["rejected"] and result["bad_publications"]==0 and dashboard and dashboard[0]["t"]<good
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("out",type=Path);parser.add_argument("--runtime",action="store_true")
    a=parser.parse_args();asyncio.run(run(a.out,a.runtime))
