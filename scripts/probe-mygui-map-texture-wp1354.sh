#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
mygui=/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI
flags=(-std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror -ffunction-sections -fdata-sections
    -I"$root" -isystem "$mygui" -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
for unit in OsgMyGuiBridge OsgResourceLowering; do
    g++ "${flags[@]}" -MD -MF "$output/$unit.o.d" -c "$root/platform/ps3/osg/$unit.cpp" -o "$output/$unit.o"
done
g++ "${flags[@]}" -MD -MF "$output/probe.o.d" -c "$root/tests/renderer/probe_mygui_map_texture_wp1354.cpp" -o "$output/probe.o"
g++ -Wl,--gc-sections "$output/probe.o" "$output/OsgMyGuiBridge.o" "$output/OsgResourceLowering.o" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/probe"
"$output/probe" > "$output/probe.log"
cat "$output/probe.log"
python3 - "$root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, output = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root / 'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked = {}
def check(path):
    path = Path(path).resolve(strict=True)
    checked[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    return checked[str(path)]
for name in ('OsgMyGuiBridge', 'OsgResourceLowering', 'probe'):
    for path in compiled_dependencies(output / (name + '.o')): check(path)
    check(output / (name + '.o')); check(output / (name + '.o.d'))
for name in ('probe', 'probe.log'): check(output / name)
check(root / 'scripts/probe-mygui-map-texture-wp1354.sh')
bridge = root / 'platform/ps3/osg/OsgMyGuiBridge.cpp'
assert check(bridge) == 'ea128d1aed21f044742f7d91ad14f171c6f068f2b9b8fcab9ffce0272e9570bd'
for path in ('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib/libosg.a',
             '/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib/libOpenThreads.a'):
    check(path)
log = (output / 'probe.log').read_text()
assert log.count('cpu_image=0 sampled_width=1 sampled_height=1 sampled_argb=ff000000') == 2
assert log.count('cpu_image=1 sampled_argb=78123456') == 2
assert 'WP1354_MAP_TRANSPORT_GAP_REPRODUCED map_fixed=0 gpu_rendering_tested=0' in log
report = dict(work_package='WP-1354', shipped_ui_bridge_unchanged=True,
    actual_bridge_compiled=True, image_backed_color_and_alpha_preserved=True,
    image_less_local_and_global_shapes_sample_opaque_black=True,
    map_fixed=False, gpu_rendering_tested=False, production_baseline_promoted=False,
    checked_files_sha256=checked)
(output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('WP1354_MAP_PROBE_EVIDENCE files=' + str(len(checked)))
PY
