#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${1:?Expected new output directory}"
if [[ -e "$output" ]]; then
    [[ "${2:-}" == --retry-unfinished && ! -e "$output/result.json" ]]
fi
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
mygui=/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI
flags=(-std=c++20 -O1 -g -Wall -Wextra -Wpedantic -Werror -ffunction-sections -fdata-sections
    -fsanitize=address,undefined -fno-omit-frame-pointer -I"$root" -isystem "$mygui" -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
for unit in OsgMyGuiBridge OsgResourceLowering; do
    extra=()
    # This isolated consumer omits unused MyGUI singleton implementations;
    # vptr metadata in dead methods otherwise keeps their RTTI unresolved.
    [[ "$unit" != OsgMyGuiBridge ]] || extra=(-fno-sanitize=vptr)
    g++ "${flags[@]}" "${extra[@]}" -MD -MF "$output/$unit.o.d" -c "$root/platform/ps3/osg/$unit.cpp" -o "$output/$unit.o"
done
g++ "${flags[@]}" -MD -MF "$output/test.o.d" -c "$root/tests/renderer/test_local_map_capture_wp1364.cpp" -o "$output/test.o"
g++ -fsanitize=address,undefined -Wl,--gc-sections "$output/test.o" "$output/OsgMyGuiBridge.o" "$output/OsgResourceLowering.o" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/test"
ASAN_OPTIONS=detect_leaks=1 "$output/test" > "$output/test.log"
cat "$output/test.log"
python3 - "$root" "$output" <<'PY'
import hashlib,json,sys
from pathlib import Path
root,output=(Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0,str(root/'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked={}
def check(p):
    p=Path(p).resolve(strict=True); checked[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ('OsgMyGuiBridge','OsgResourceLowering','test'):
    for p in compiled_dependencies(output/(name+'.o')): check(p)
    check(output/(name+'.o')); check(output/(name+'.o.d'))
for name in ('test','test.log'): check(output/name)
check(root/'scripts/check-local-map-capture-wp1364.sh')
for name in ('libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/name)
assert 'WP1364_LOCAL_MAP_HOST_PASS ' in (output/'test.log').read_text()
(output/'result.json').write_text(json.dumps(dict(work_package='WP-1364',host_tests_passed=True,
    actual_osg_callbacks_and_ui_bridge=True,asan_ubsan=True,ui_bridge_vptr_instrumentation=False,gpu_rendering_tested=False,
    checked_files_sha256=checked),indent=2)+'\n')
PY
