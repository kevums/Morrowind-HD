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
g++ "${flags[@]}" -MD -MF "$output/test.o.d" -c "$root/tests/renderer/test_global_map_publication_wp1360.cpp" -o "$output/test.o"
g++ -Wl,--gc-sections "$output/test.o" "$output/OsgMyGuiBridge.o" "$output/OsgResourceLowering.o" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/test"
"$output/test" > "$output/test.log"
cat "$output/test.log"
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
for name in ('OsgMyGuiBridge', 'OsgResourceLowering', 'test'):
    for path in compiled_dependencies(output / (name + '.o')): check(path)
    check(output / (name + '.o')); check(output / (name + '.o.d'))
for name in ('test', 'test.log'): check(output / name)
check(root / 'scripts/check-global-map-publication-wp1360.sh')
for path in ('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib/libosg.a',
             '/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib/libOpenThreads.a'):
    check(path)
assert 'WP1360_GLOBAL_MAP_PUBLICATION_PASS ' in (output / 'test.log').read_text()
(output / 'result.json').write_text(json.dumps(dict(work_package='WP-1360', host_tests_passed=True,
    actual_ui_bridge_compiled=True, gpu_rendering_tested=False, checked_files_sha256=checked), indent=2) + '\n')
PY
