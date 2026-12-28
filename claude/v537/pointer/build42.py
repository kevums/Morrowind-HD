"""Game member 42 (controllermanager.cpp) after psreal-street-controller-v500 (WSL).

    python3 -B claude/v537/pointer/build42.py tree          once: replay the shipped object byte for byte, keep its compiler tree
    python3 -B claude/v537/pointer/build42.py NAME          compile edits.py's text there, publish DIAG/NAME with a receipt
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLAUDE = HERE.parents[1]
DIAG = CLAUDE.parent / 'openmw-ps3/artifacts/diagnostics'
PARENT = DIAG / 'psreal-street-controller-v500'
BEFORE = 'f47aa44df0c54336dba11249ef283d45b19eb8de9f76d6b655259563b1b7cc51'
KEEP = Path('/home/kevums/.cache/openmw-ps3/claude-v536/tree-42')
STAMP = KEEP.with_suffix('.json')
MEMBER = 'controllermanager.cpp.obj'


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def replay():
    """The chain of claude/v500/input.py (pad), with everything it writes sent to this folder."""
    work = HERE / 'control'
    work.mkdir(exist_ok=True)
    sys.path[:0] = [str(CLAUDE / 'v478/speak'), str(CLAUDE / 'v498/voice')]
    sys.argv = sys.argv[:1]
    import build_controller_v498 as original
    original.base.OUT = work
    original.prev.NAME = str(work / '494')
    original.NAME = str(work / '498')

    def last(tree, source, obj, flags, env):
        original.build(tree, source, obj, flags, env)
        source.write_bytes((PARENT / source.name).read_bytes())
        subprocess.run([*flags, '-c', source, '-o', obj], cwd=tree, env=env, check=True)
        assert digest(obj) == BEFORE, digest(obj)
        assert not KEEP.exists(), KEEP
        shutil.copytree(tree, KEEP)
        moved = [str(f).replace(str(tree), str(KEEP)) for f in flags]
        there = KEEP / source.relative_to(tree)
        extra = {k: v.replace(str(tree), str(KEEP)) for k, v in env.items() if os.environ.get(k) != v}
        again = KEEP / 'control.obj'
        subprocess.run([*moved, '-c', there, '-o', again], cwd=KEEP, env={**os.environ, **extra}, check=True)
        assert digest(again) == BEFORE, ('moved tree', digest(again))
        STAMP.write_text(json.dumps(dict(source=str(there), flags=moved, env=extra, control=BEFORE), indent=1))
        print('tree-42 reproduces', BEFORE, flush=True)

    original.base.mic.main(followup=last)


def candidate(name):
    import edits
    data = json.loads(STAMP.read_bytes())
    assert data['control'] == BEFORE
    raw = (PARENT / 'controllermanager.cpp').read_bytes()
    text = edits.controller(raw.decode())
    source = Path(data['source'])
    source.write_bytes(text.encode())
    shutil.copyfile(edits.HEADER, KEEP / 'platform/ps3/input' / edits.HEADER.name)
    obj = KEEP / 'candidate.obj'
    run = subprocess.run([*data['flags'], '-c', str(source), '-o', str(obj)], cwd=KEEP, env={**os.environ, **data['env']},
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode:
        lines = run.stdout.decode(errors='replace').splitlines()
        shown = [i for i, line in enumerate(lines) if 'error' in line][:12]
        raise SystemExit('\n'.join('\n'.join(lines[i:i + 6]) for i in shown) or '\n'.join(lines[-60:]))
    out = DIAG / name
    assert not out.exists(), out
    pending = DIAG / ('.' + name)
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    shutil.copyfile(obj, pending / MEMBER)
    shutil.copyfile(source, pending / source.name)
    receipt = dict(command_index=162, diagnostic=False, parent=PARENT.name,
                   parent_receipt_sha256=digest(PARENT / 'native-build.json'),
                   members=[dict(command_index=162, member_index=42, member=MEMBER, object_path=MEMBER,
                                 before_sha256=BEFORE, after_sha256=digest(obj))],
                   control_reproduced=BEFORE, source_sha256=digest(source), note=edits.NOTE,
                   headers={str(Path(p).relative_to(CLAUDE.parent)): digest(p)
                            for p in (edits.HEADER, HERE / 'edits.py', Path(__file__).resolve())})
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('built', name, digest(obj), flush=True)


if __name__ == '__main__':
    replay() if sys.argv[1] == 'tree' else candidate(sys.argv[1])
