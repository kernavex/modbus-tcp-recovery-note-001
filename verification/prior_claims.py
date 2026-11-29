"""Note 001 extraction of upstream prior_claims.py; Note 002 queue recount omitted."""
import csv,io,json,struct,statistics,zipfile,sys
from pathlib import Path
import pandas as pd
from causal import read
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'analysis'))
from observer import verify
o=R/'research-program'
with zipfile.ZipFile(next((R/'evidence/prior').glob('*.zip'))) as z:
    early=json.loads(z.read('evidence/timing/timing.json'))
    for r in early:
        name=f"evidence/timing/{r['repeat']}/{r['policy']}"
        cr=dict((x['event'],float(x['elapsed_s'])) for x in csv.DictReader(io.StringIO(z.read(name+'.csv').decode())))
        assert abs(r['total_s']-(cr['APP']-cr['link_up']))<.001
        assert ' 102' in z.read(name+'.log').decode()
raw=R/'revision/raw/node-js-repeat'
node=[json.loads(x.split(' ',1)[1]) for x in (raw/'node.log').read_text().splitlines() if x.startswith('KVJSON ')]
m=json.loads((raw/'check.json').read_text());u=m['up']
tcp=next(x['t'] for x in node if x['kind']=='tcp' and x['t']>=u);good=next(x['t'] for x in node if x['kind']=='good' and x['t']>=u)
out=dict(early_mean={k:statistics.mean(x['total_s'] for x in early if x['policy']==k) for k in ('fixed','backoff')},
    observer=verify(R/'evidence/network-captures/readiness'),good=good,up=u,tcp=tcp,false_green=good-tcp,without_data=good-u,rejected=sum(x['kind']=='reject' and tcp<=x['t']<good for x in node))
(o/'legacy-controls.json').write_text(json.dumps(out,indent=2))
