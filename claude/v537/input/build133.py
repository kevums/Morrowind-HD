"""Move input runtime (Ps3OpenMwInputRuntime.cpp, link slot 133) after psreal-street-move-v500: it hands out the wand's buttons.

    cd "/mnt/h/OpenMW PS3/openmw-ps3" && python3 -B ../claude/v537/input/build133.py NAME         (WSL)

Replays the recorded chain in a private folder, must arrive at the shipped object, then changes the text (edits.runtime).
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLAUDE = HERE.parents[1]
sys.path[:0] = [str(CLAUDE / 'v478/speak')]
import build_runtime_v478 as runtime
sys.path.insert(0, str(HERE))
sys.modules.pop('edits', None)
import edits

NAME = sys.argv[1]
base = runtime.base
digest = base.inventory.digest
PRIOR = base.inventory.DIAG / 'psreal-street-move-v500'
source = (CLAUDE / 'v500/input.py').read_text(encoding='utf-8')
scope = {}
exec(compile(source[source.index('def once('):source.index('def pad(')], 'claude/v500/input.py', 'exec'), scope)   # once, move
stock = base.edit
base.edit = lambda text: scope['move'](stock(text))
base.OUT = HERE / 'control133'


def build(tree, src, obj, flags, env, index, member, before, parent):
    base.build(tree, src, obj, flags, env, index, member, before, parent)
    prior = json.loads((PRIOR / 'result.json').read_bytes())
    row, = prior['members']
    shipped = digest(obj)
    assert shipped == row['candidate_object_sha256'] == digest(PRIOR / member), shipped
    assert src.read_text() == (PRIOR / 'Ps3OpenMwInputRuntime.cpp').read_text()
    print('the shipped object comes back', shipped, flush=True)
    src.write_text(edits.runtime(src.read_text()))
    run = subprocess.run([*flags, '-c', src, '-o', obj], cwd=tree, env=env, capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(run.stdout + run.stderr)
    out = base.inventory.DIAG / NAME
    assert not out.exists(), out
    out.mkdir()
    shutil.copyfile(obj, out / member)
    shutil.copyfile(src, out / src.name)
    receipt = dict(members=[dict(row, control_object_sha256=shipped, candidate_object_sha256=digest(obj))],
                   parent_receipt_sha256=digest(PRIOR / 'result.json'), control_reproduced=True, source_sha256=digest(src),
                   edits_sha256=digest(HERE / 'edits.py'))
    (out / 'result.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('built', NAME, digest(obj), flush=True)


base.inventory.finish = build
base.inventory.microphone_unit(True)
