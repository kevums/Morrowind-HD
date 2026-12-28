#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="$(realpath "${1:?Expected prepared source directory}")"
output="$(realpath -m "${2:?Expected new output directory}")"
[[ ! -e "$output" ]]
mkdir -p "$output"
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
mygui=/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI
mygui_lib=/home/kevums/.cache/openmw-ps3/wp440-script-clean/build-host/lib/libMyGUIEngineStatic.a
flags=(-std=c++20 -O1 -g -Wall -Wextra -Wpedantic -Werror -ffunction-sections -fdata-sections
    -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie
    -I"$root" -I"$root/platform/ps3/osg" -I"$root/platform/ps3/renderer"
    -isystem "$mygui" -isystem "$osg/build-host/include"
    -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
g++ "${flags[@]}" -MD -MF "$output/lowering.o.d" -c "$root/platform/ps3/osg/OsgResourceLowering.cpp" -o "$output/lowering.o"
for variant in control candidate; do
    enabled=0; [[ "$variant" != candidate ]] || enabled=1
    prefix="$source_root/$variant"
    for part in probe bridge; do
        source="$root/tests/renderer/probe_preview_consumer_recovery_wp1367.cpp"
        [[ "$part" != bridge ]] || source="$prefix/platform/ps3/osg/OsgMyGuiBridge.cpp"
        g++ -I"$prefix" "${flags[@]}" -DWP1367_PREVIEW_CANDIDATE="$enabled" \
            -MD -MF "$output/$variant-$part.o.d" -c "$source" -o "$output/$variant-$part.o"
    done
    g++ -no-pie -fsanitize=address,undefined -Wl,--gc-sections "$output/$variant-probe.o" \
        "$output/$variant-bridge.o" "$output/lowering.o" "$osg/build-host/lib/libosg.a" \
        "$osg/build-host/lib/libOpenThreads.a" "$mygui_lib" -lfreetype -lGL -pthread -ldl -o "$output/$variant"
    ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$output/$variant" > "$output/$variant.log"
done
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, source, out = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root/'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_preview_consumer_wp1367 import BASE, BASE_SHA, header
from prepare_preview_recovery_wp1367 import ui_source as transform
checked = {}
def check(path, expected=None):
    p=Path(path).resolve(strict=True); h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert expected is None or h == expected, str(p)
    checked[str(p)]=h
    return p
check(BASE, BASE_SHA)
manifest=json.loads(check(source/'source-manifest.json').read_bytes())
check(manifest['preparer'], manifest['preparer_sha256'])
for row in manifest['files']:
    for role in ('original','control','candidate'): check(row[role], row[role+'_sha256'])
    method=header if row['relative'].endswith('.hpp') else transform
    assert method(Path(row['control']).read_text()) == Path(row['candidate']).read_text()
for p,row in manifest['helpers'].items(): check(p,row['sha256']); check(row['candidate'],row['sha256'])
check(manifest['retained_observation'],manifest['retained_observation_sha256'])
for name in ('lowering','control-probe','control-bridge','candidate-probe','candidate-bridge'):
    obj=check(out/(name+'.o')); check(str(obj)+'.d')
    for dependency in compiled_dependencies(obj): check(dependency)
for name,enabled in (('control',0),('candidate',1)):
    check(out/name); log=check(out/(name+'.log')).read_text()
    assert f'WP1367_PREVIEW_CONSUMER_PASS candidate={enabled}' in log and 'gpu_rendered=0' in log
for p in ('tests/renderer/probe_preview_consumer_recovery_wp1367.cpp','scripts/probe-preview-consumer-recovery-wp1367.sh'):
    check(root/p)
for p in ('libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/p)
check('/home/kevums/.cache/openmw-ps3/wp440-script-clean/build-host/lib/libMyGUIEngineStatic.a')
result=dict(work_package='WP-1367',actual_ui_bridge_compiled=True,asan_ubsan_passed=True,
    control_black_fallback_reproduced=True,candidate_borrowed_gpu_handle_received=True,
    uv_origin_and_cache_switch_verified=True,premultiplied_alpha_preserved=True,
    stale_foreign_and_resized_rejected=True,unpublished_preview_nonfatal_skip=True,cpu_texture_behavior_retained=True,
    borrowed_handle_never_released_by_ui=True,lease_expires_without_texture_cycle=True,
    unpublished_preview_no_upload_or_submission=True,gpu_producer_implemented=False,gpu_rendered=False,native_built=False,physical_ps3_evidence=False,
    production_baseline_promoted=False,checked_files_sha256=checked)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('WP1367_PREVIEW_CONSUMER_HOST_PASS files='+str(len(checked))+' gpu_rendered=0')
PY
