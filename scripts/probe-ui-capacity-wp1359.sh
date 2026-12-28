#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="${1:?Expected prepared source directory}"
output="${2:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
mygui=/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -ffunction-sections -fdata-sections
    -I"$root" -I"$root/platform/ps3/osg" -isystem "$mygui" -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
g++ "${flags[@]}" -MD -MF "$output/lowering.o.d" -c "$root/platform/ps3/osg/OsgResourceLowering.cpp" -o "$output/lowering.o"
for variant in control candidate; do
    prefix="$root/artifacts/diagnostics/wp1357-ui-observation-source-v1"
    [[ "$variant" != candidate ]] || prefix="$source_root/candidate"
    for part in probe bridge; do
        source="$root/tests/renderer/probe_ui_capacity_wp1359.cpp"
        [[ "$part" != bridge ]] || source="$prefix/platform/ps3/osg/OsgMyGuiBridge.cpp"
        g++ -I"$prefix" "${flags[@]}" -MD -MF "$output/$variant-$part.o.d" -c "$source" -o "$output/$variant-$part.o"
    done
    g++ -Wl,--gc-sections "$output/$variant-probe.o" "$output/$variant-bridge.o" "$output/lowering.o" \
        "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/$variant"
    "$output/$variant" > "$output/$variant.log"
done
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, re, sys
from pathlib import Path
root, source, output = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root / 'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked = {}
def check(path):
    p = Path(path).resolve(strict=True); h = hashlib.sha256(p.read_bytes()).hexdigest(); checked[str(p)] = h; return h
manifest = json.loads((source / 'source-manifest.json').read_bytes())
for name, row in manifest['files'].items():
    assert check(root / name) == row['original_sha256']
    assert check(source / 'candidate' / name) == row['candidate_sha256']
for name in ('lowering', 'control-probe', 'control-bridge', 'candidate-probe', 'candidate-bridge'):
    for p in compiled_dependencies(output / (name + '.o')): check(p)
    check(output / (name + '.o')); check(output / (name + '.o.d'))
for name, slots, uploads, hits in [('control', 128, 535, 0), ('candidate', 640, 0, 535)]:
    check(output / name); check(output / (name + '.log'))
    log = (output / (name + '.log')).read_text()
    assert f'WP1359_UI_CAPACITY_HOST_PASS slots={slots}' in log
    rows = [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in log.splitlines() if line.startswith('OPENMW_PS3_WP1357_UI_CACHE ')]
    frames = {int(row['frame']): row for row in rows}
    assert frames[103]['geometry_uploads'] == frames[103]['capacity'] == str(uploads)
    assert frames[103]['geometry_hits'] == str(hits)
    assert frames[105]['modified'] == '1' and frames[105]['capacity'] == '0'
check(source / 'source-manifest.json'); check(root / 'scripts/probe-ui-capacity-wp1359.sh')
for p in ('libosg.a', 'libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib') / p)
report = dict(work_package='WP-1359', actual_bridge_compiled=True, control_churn_reproduced=True,
    warm_535_array_uploads=0, warm_535_array_hits=535, deferred_handles_retained=True,
    modified_array_still_updates=True, all_resources_released=True, gpu_rendering_tested=False,
    checked_files_sha256=checked)
(output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('WP1359_HOST_PROBE_PASS files=%d uploads=0 hits=535' % len(checked))
PY
