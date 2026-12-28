#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="$(realpath -m "${1:?Expected new output directory}")"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
g++ -std=c++20 -O1 -g -Wall -Wextra -Wpedantic -Werror -fsanitize=address,undefined \
    -fno-omit-frame-pointer -fno-pie -no-pie -I"$root" \
    -isystem "$osg/build-host/include" \
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include" \
    -MD -MF "$output/probe.d" "$root/tests/renderer/probe_preview_lifecycle_wp1367.cpp" \
    "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/probe"
ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$output/probe" > "$output/probe.log"
python3 - "$root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, out = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root/'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked = {}
def check(path):
    p=Path(path).resolve(strict=True); checked[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest(); return p
for p in compiled_dependencies(out/'probe'): check(p)
for p in ('probe','probe.d','probe.log'): check(out/p)
for p in ('libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/p)
check(root/'scripts/probe-preview-lifecycle-wp1367.sh')
assert 'WP1367_PREVIEW_LIFECYCLE_PASS' in (out/'probe.log').read_text()
result=dict(work_package='WP-1367',real_osg_callbacks=True,asan_ubsan_passed=True,
    bounded_retry_and_generation=True,draw_once_storage_retained=True,frame_borrow_lifetime=True,
    pool_byte_and_slot_limits=True,expired_storage_fenced=True,partial_allocation_released=True,
    cropped_raster_bounds=True,packet_gl_origin_preserved=True,gpu_rendered=False,native_built=False,physical_ps3_evidence=False,
    checked_files_sha256=checked)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('WP1367_PREVIEW_LIFECYCLE_HOST_PASS files='+str(len(checked))+' gpu_rendered=0')
PY
