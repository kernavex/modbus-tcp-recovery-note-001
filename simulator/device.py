"""Read-only loopback FC03 simulator and independent authoritative source ledger."""
import asyncio
import gzip
import json
import random
import resource
import socket
import struct
import time
from pathlib import Path

now = time.monotonic
REQUEST = struct.Struct(">HHHBBHH")
SAMPLE = struct.Struct(">IIQH")  # epoch, sequence, source monotonic ns, value

def flush(path, rows):
    with gzip.open(path, "wt", compresslevel=2) as file:
        for row in rows:
            file.write(json.dumps(row, separators=(",", ":")) + "\n")

async def serve(pipe, directory, slots, service, seed, verbose, initial_epoch=1, fixed_port=0):
    rows, peers = [], set()
    gate = asyncio.Semaphore(slots)
    rng = random.Random(seed)
    epoch, seq, mode, active = initial_epoch, 0, "ok", 0
    snapshot = None
    frozen = None
    listener, port = None, fixed_port

    def event(kind, *args):
        rows.append((now(), kind, *args))

    def update():
        nonlocal seq, snapshot
        seq += 1
        stamp = time.monotonic_ns()
        snapshot = (epoch, seq, stamp, (seq // 7) % 83)
        event("truth", *snapshot)

    async def tick():
        while True:
            update()
            await asyncio.sleep(.05)

    async def monitor():
        prev, cpu = now(), time.process_time()
        while True:
            await asyncio.sleep(.1)
            t, used = now(), time.process_time()
            event("resource", (used-cpu)/(t-prev), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  len(peers), active, max(0, t-prev-.1))
            prev, cpu = t, used

    async def handle(reader, writer):
        nonlocal active
        if mode in ("down","reset"):
            writer.close()
            return
        peers.add(writer)
        peer = writer.get_extra_info("peername")[1]
        event("accept", peer)
        try:
            while True:
                raw = await reader.readexactly(12)
                tid, proto, length, unit, fc, addr, count = REQUEST.unpack(raw)
                if (proto,length,unit,fc,addr,count) != (0,6,1,3,0,9):
                    break
                if verbose:
                    event("request", peer, tid)
                if mode == "silent":
                    continue
                async with gate:
                    active += 1
                    try:
                        wait = service + (rng.uniform(.015,.085) if mode == "variable" else 0)
                        if wait:
                            await asyncio.sleep(wait)
                        source = frozen if mode == "stale" else snapshot
                        body = b"\x03\x12" + SAMPLE.pack(*source)
                        if mode == "exception":
                            body = b"\x83\x06"
                        frame = struct.pack(">HHHB", tid, 0, 1+len(body), 1) + body
                        writer.write(frame)
                        await writer.drain()
                        if verbose:
                            event("reply", peer, tid, source[0], source[1], frame.hex())
                    finally:
                        active -= 1
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            peers.discard(writer)
            writer.close()
            event("close", peer)

    async def listen():
        nonlocal listener,port
        listener = await asyncio.start_server(handle, "127.0.0.1", port, backlog=1536, reuse_address=True)
        port = listener.sockets[0].getsockname()[1]

    update()
    await listen()
    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()
    loop.add_reader(pipe.fileno(), lambda: queue.put_nowait(pipe.recv()))
    tasks = [asyncio.create_task(x()) for x in (tick,monitor)]
    pipe.send((port, now()))
    try:
        while True:
            cmd = await queue.get()
            if cmd == "stop":
                break
            if cmd in ("down","reset"):
                frozen = snapshot
                mode = cmd
                listener.close()
                for w in list(peers):
                    if cmd == "reset":
                        w.get_extra_info("socket").setsockopt(socket.SOL_SOCKET, socket.SO_LINGER,struct.pack("ii",1,0))
                    w.transport.abort()
                # close() removes the listener synchronously. Finish old streams independently.
                listener = None
                mode = cmd
            else:
                if cmd == "restart":
                    epoch += 1
                    seq = 0
                    update()
                mode = "ok" if cmd in ("up","restart") else cmd
                if listener is None:
                    await listen()
            t = now()
            rows.append((t,"gate",cmd))
            pipe.send(t)
    finally:
        loop.remove_reader(pipe.fileno())
        if listener:
            listener.close()
        for task in tasks:
            task.cancel()
        for w in list(peers):
            w.close()
        flush(Path(directory)/"device.jsonl.gz", rows)

def device_main(*args):
    asyncio.run(serve(*args))
