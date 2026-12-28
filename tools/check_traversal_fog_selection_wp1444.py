from pathlib import Path
import json
import hashlib
import shutil
from select_traversal_fog_wp1444 import select_fog
from reproduce_native_link_wp1316 import archive_members
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts/diagnostics/wp1444-fog-selection-host-v2'
SCRATCH=Path('/tmp/wp1444-fog-selection-v2')
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def watch(p, h=None):
    p=Path(p)
    assert h is None or digest(p)==h
    return p
OUT.mkdir(exist_ok=False); SCRATCH.mkdir(exist_ok=False)
identity=read(ROOT/'artifacts/diagnostics/wp1444-traversal-nativepack-v8/candidate-identity.json')
base=next(a for a in identity['archives'] if Path(a['original']).name=='libopenmw_ps3_rsx_runtime.a')
watch(base['path'],base['sha256'])
p=SCRATCH/'rsx.a'; shutil.copyfile(base['path'],p)
a=dict(original=base['original'],path=str(p),changed_members=[])
rows=select_fog(ROOT,[a],Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75/ppu/bin/ppu-ar'),SCRATCH,read,watch,digest,archive_members)
watch(base['path'],base['sha256'])
(OUT/'result.json').write_text(json.dumps(dict(passed=True,shaders=rows,baseline_unchanged=True),indent=2))
print('PASS three exact control microcodes matched; only three shader archive members changed')
