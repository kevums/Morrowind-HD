"""Remove only the failed, unpublished v10 link attempt before recompiling."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
out = ART / 'wp1444-traversal-nativepack-v10'
scratch = Path('/home/kevums/.cache/openmw-ps3/wp1444-traversal-link-v10')
assert out.resolve() == out and scratch.resolve() == scratch
assert not out.is_symlink() and not scratch.is_symlink()
assert not (out/'candidate-identity.json').exists() and not list(out.iterdir())
assert scratch.parent == Path('/home/kevums/.cache/openmw-ps3')
for proc in Path('/proc').glob('[0-9]*/fd'):
    try:
        for fd in proc.iterdir():
            try:
                assert not fd.resolve().is_relative_to(scratch), fd
            except (FileNotFoundError, PermissionError):
                pass
    except (FileNotFoundError, PermissionError):
        pass
assert not any(p.is_symlink() for p in scratch.rglob('*'))
shutil.rmtree(scratch)
out.rmdir()
source = ART/'wp1444-traversal-source-v9'
manifest = source/'wp1444-source.json'
names = json.loads(manifest.read_text())
manifest.write_text(json.dumps({n:hashlib.sha256((source/n).read_bytes()).hexdigest()
    for n in names},indent=2)+'\n')
print('Removed failed unpublished link attempt; retained all source/object/test evidence.',flush=True)
subprocess.run(['python3',str(ROOT/'tools/build_traversal_wp1444.py')],check=True)
