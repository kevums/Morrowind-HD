"""Game member 6, mwrender/npcanimation.cpp: a change of view keeps the resource caches (v5.36, 2026-12-22).

    python3 -B claude/v536/npc/build6.py NAME          (WSL, about 5 minutes)

Replays the chain behind the linked object (claude/light453/build_npcanimation.py) until it gives 5.35's member 6 byte
for byte, then compiles that source with view.inc. Output artifacts/diagnostics/NAME.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'claude/light453'), str(ROOT / 'openmw-ps3/tools')]
import build_npcanimation as shipped   # noqa: E402
from build_npcanimation import DIAG, SOURCE, build, deps, digest, once, write_source   # noqa: E402

BEFORE = '45486bb5ffbf482ba27f91b239b678ce979d7ff493aaf56cd84294d554f090af'   # claude-v453-npcanimation, in 5.35

CLEAR = """        // Live world nodes retain their own references. Evict only cached templates so
        // the replacement skeleton can reuse their memory at the view-change peak.
        mResourceSystem->clearCache();
        std::printf("OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=resource_cache_cleared\\n");
"""
KEEP = """        ps3ReleaseUnusedResources(*mResourceSystem);
        std::printf("OPENMW_PS3_NPC_VIEW_CHANGE schema=1 stage=resource_cache_cleared\\n");
"""
HELPERS = """#endif

#if defined(__PSL1GHT__) && defined(OPENMW_PS3_DEEP_MEMORY_TELEMETRY)
    bool sPs3NpcRebuildTelemetryActive = false;
"""


def edited(text):
    text = once(text, CLEAR, KEEP)
    text = once(text, HELPERS, (HERE / 'view.inc').read_text(encoding='utf-8') + HELPERS)
    return text


def run(work, name):
    root, view, flags, recipe, _ = build(work, work / 'wrist-control')
    obj, dep = work / 'stage.obj', work / 'stage.d'
    shipped.prev_run_until_object(work, root, view, flags)
    assert digest(obj) == shipped.PREVIEW, digest(obj)
    text = (view / SOURCE).read_text()
    for old, new in shipped.EDITS:
        text = once(text, old, new)

    def compile_(content):
        (view / SOURCE).write_text(content)
        write_source(root, view)
        subprocess.run([*flags, '-MD', '-MF', dep, '-o', obj, '-c', root / SOURCE], cwd=work, check=True)
        return deps(dep)

    before = compile_(text)
    assert digest(obj) == BEFORE, ("5.35's member 6 not reproduced", digest(obj))
    print("reproduces 5.35's member 6", BEFORE, flush=True)
    text = edited(text)
    after = compile_(text)
    changed = {Path(p).resolve() for p in after if p in before and after[p] != before[p]}
    assert changed == {(root / SOURCE).resolve()} and before.keys() <= after.keys(), changed
    out = DIAG / name
    assert not out.exists(), out
    out.mkdir()
    shutil.copyfile(obj, out / 'npcanimation.cpp.obj')
    (out / 'npcanimation.cpp').write_text(text)
    receipt = dict(command_index=162, member_index=6, member='npcanimation.cpp.obj', target=recipe['target'],
                   control_object_sha256=BEFORE, candidate_object_sha256=digest(obj), object_path='npcanimation.cpp.obj',
                   control_unique_inputs=len(before), candidate_unique_inputs=len(after),
                   source_sha256=digest(out / 'npcanimation.cpp'), chained_after='claude-v453-npcanimation',
                   host_test_passed=False, linked=False,
                   description='A change between first and third person keeps every resource still in use, and all of '
                               'them while main memory is plentiful')
    (out / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, digest(obj), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == '--namespace':
        run(Path(sys.argv[2]), sys.argv[3])
    else:
        with TemporaryDirectory(prefix='claude-npc-v536-') as temporary:
            subprocess.run(['unshare', '--user', '--map-root-user', '--mount', '--propagation', 'private',
                            sys.executable, '-B', str(Path(__file__).resolve()), '--namespace', temporary, sys.argv[1]],
                           check=True)
