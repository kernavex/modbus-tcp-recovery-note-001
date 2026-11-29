// Compatibility harness only; runs the exact Function body in Node.js.
const fs=require("node:fs");
const path=require("node:path");
const code=fs.readFileSync(path.join(__dirname,"read.js"),"utf8");
const run=new Function("global","context","env","node","msg",code);
const state=new Map();
const services=new Map([["net",require("node:net")],["clock",process.hrtime.bigint]]);
const sink={send:arr=>arr.filter(Boolean).forEach(m=>console.log("KVJSON "+JSON.stringify(m.payload)))};
setInterval(()=>run(services,state,{get:k=>process.env[k]},sink,{}),150);
