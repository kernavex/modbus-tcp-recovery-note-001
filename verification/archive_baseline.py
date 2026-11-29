"""Repeat the old 999-pair audit without writing into the original revision."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'revision/src'))
import archive_audit
with TemporaryDirectory() as d:
    t=Path(d);(t/'data').mkdir();archive_audit.REV=t;archive_audit.audit()
    new=json.loads((t/'data/archive-check.json').read_text())
    assert new==json.loads((R/'revision/data/archive-check.json').read_text())
    (R/'research-program/baseline-repeat.json').write_text(json.dumps(new))
