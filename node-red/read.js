// Body of the Node-RED Function node. Tick every 150 ms. One outstanding request.
const net = global.get("net");
const clock = global.get("clock");
const t = () => Number(clock()) / 1e9;
let s = context.get("socket");
if (context.get("pending")) {
    if (t() - context.get("sent") < .6) return null;
    if (s) s.destroy();
    context.set("pending", false);
}
if (t() < (context.get("next") || 0)) return null;
if (!s || s.destroyed) {
    s = net.createConnection({host:"127.0.0.1", port:Number(env.get("KV_PORT"))});
    context.set("socket",s);
    let buffer = Buffer.alloc(0);
    s.on("connect", () => node.send([null,{payload:{kind:"tcp",t:t()}}]));
    s.on("error", () => s.destroy());
    s.on("close", () => {
        if (s !== context.get("socket")) return;
        context.set("socket",null);
        context.set("pending",false);
        context.set("next",t()+.25);
    });
    s.on("data", chunk => {
        if (s !== context.get("socket")) return;
        buffer = Buffer.concat([buffer,chunk]);
        if (buffer.length < 7) return;
        const length = buffer.readUInt16BE(4);
        if (length !== 21 || !context.get("pending")) { s.destroy(); return; }
        if (buffer.length < length+6) return;
        if (buffer.length !== 27 || buffer.readUInt16BE(0) !== context.get("tid") ||
            buffer.readUInt16BE(2)!==0 || buffer[6]!==1 || buffer[7]!==3 || buffer[8]!==18) { s.destroy(); return; }
        const epoch=buffer.readUInt32BE(9), seq=buffer.readUInt32BE(13);
        const stamp=Number(buffer.readBigUInt64BE(17))/1e9, value=buffer.readUInt16BE(25);
        const at=t(), prev=context.get("last");
        if (at>=stamp && at-stamp<=.2 && (!prev || epoch>prev.epoch ||
            (epoch===prev.epoch && seq>=prev.seq && stamp>=prev.stamp))) {
            const payload={kind:"good",t:at,epoch,seq,stamp,value};
            context.set("last",payload);
            node.send([{payload},null]);
        } else node.send([null,{payload:{kind:"reject",t:at,epoch,seq}}]);
        context.set("pending",false);
        buffer=Buffer.alloc(0);
    });
}
const tid=((context.get("tid")||0)+1)%65536;
context.set("tid",tid);
const req=Buffer.from("000000000006010300000009","hex");
req.writeUInt16BE(tid);
context.set("sent",t());
context.set("pending",true);
s.write(req);
return null;
