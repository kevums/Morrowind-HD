"""Restore the retained dialogue optimization; repair water ordering and heap admission."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-traversal-source-v9'


def main():
    assert not OUT.exists()
    # v8 rebuilt dialogue against a stale restored header. The native baseline
    # already has WP1296's move, so keep v7 and its original dialogue objects.
    shutil.copytree(ART / 'wp1444-traversal-source-v7', OUT)
    name = 'platform/ps3/world/ExteriorTraversal.hpp'
    shutil.copyfile(ROOT / name, OUT / name)
    for guard in ('HeapGrowthGuard.hpp', 'HeapGrowthGuard.cpp'):
        shutil.copyfile(ROOT / 'platform/ps3/world' / guard, OUT / 'platform/ps3/world' / guard)
    water = 'apps/openmw/mwrender/water.cpp'
    original = ART / 'wp1364-local-map-source-v5/candidate' / water
    assert hashlib.sha256(original.read_bytes()).hexdigest() == '4522df033343b421666e1733e48bb7395726b4a82bb79c7801903ed9a3af6257'
    s = original.read_text()
    old = 'stateSet.setRenderBinDetails(0, "OpenMWPS3WorldBin",'
    assert s.count(old) == 1
    s = s.replace(old, '''// Transparent water must follow opaque scenery and every terrain
            // blend layer. Bin zero let those later layers overwrite its color.
            stateSet.setRenderBinDetails(RenderBin_Water, "OpenMWPS3WorldBin",''')
    s = s.replace('"render_bin=OpenMWPS3WorldBin bin=0 override=1 "',
                  '"render_bin=OpenMWPS3WorldBin bin=9 override=1 "')
    (OUT / water).parent.mkdir(parents=True, exist_ok=True)
    (OUT / water).write_text(s)
    p = OUT / 'wp1444-source.json'
    names = set(json.loads(p.read_text())) | {water, name,
        'platform/ps3/world/HeapGrowthGuard.hpp', 'platform/ps3/world/HeapGrowthGuard.cpp'}
    p.write_text(json.dumps({n: hashlib.sha256((OUT/n).read_bytes()).hexdigest()
        for n in sorted(names)}, indent=2) + '\n')


if __name__ == '__main__':
    main()
