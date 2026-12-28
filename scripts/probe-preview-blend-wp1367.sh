#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source_root="$(realpath "${1:?Expected prepared native source}")"
output="$(realpath -m "${2:?Expected new output directory}")"
[[ ! -e "$output" ]]
mkdir -p "$output"
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, source, out = (Path(p) for p in sys.argv[1:])
manifest=json.loads((source/'source-manifest.json').read_bytes())
inputs={}
for variant in ('control','candidate'):
    prefix=out/variant
    for p in (root/'platform/ps3').rglob('*.hpp'):
        dst=prefix/p.relative_to(root); dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(p.read_bytes())
        inputs[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ('OsgNativeShadowHandoff','OsgResourceLowering'):
        p=root/'platform/ps3/osg'/(name+'.cpp')
        (prefix/p.relative_to(root)).write_bytes(p.read_bytes()); inputs[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
    for row in manifest['files']:
        if row['relative'] in ('platform/ps3/osg/OsgRenderLeafBridge.cpp','platform/ps3/renderer/NativeWorldBackend.hpp'):
            p=Path(row[variant]); assert hashlib.sha256(p.read_bytes()).hexdigest()==row[variant+'_sha256']
            (prefix/row['relative']).write_bytes(p.read_bytes()); inputs[str(p)]=row[variant+'_sha256']
(out/'input-hashes.json').write_text(json.dumps(inputs,indent=2)+'\n')
PY
osg=/home/kevums/.cache/openmw-ps3/wp430-final/osg
for variant in control candidate; do
    enabled=0; [[ "$variant" != candidate ]] || enabled=1
    prefix="$output/$variant"
    flags=(-std=c++20 -O1 -g -Wall -Wextra -Wpedantic -Werror -ffunction-sections -fdata-sections
        -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie
        -I"$prefix" -I"$prefix/platform/ps3/osg" -I"$root"
        -isystem "$osg/build-host/include"
        -isystem "$osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include")
    objects=()
    for name in OsgRenderLeafBridge OsgNativeShadowHandoff OsgResourceLowering; do
        g++ "${flags[@]}" -MD -MF "$prefix/$name.o.d" -c "$prefix/platform/ps3/osg/$name.cpp" -o "$prefix/$name.o"
        objects+=("$prefix/$name.o")
    done
    g++ "${flags[@]}" -DWP1367_PREVIEW_CANDIDATE="$enabled" -MD -MF "$prefix/probe.o.d" \
        -c "$root/tests/renderer/probe_preview_blend_wp1367.cpp" -o "$prefix/probe.o"
    g++ -no-pie -fsanitize=address,undefined -Wl,--gc-sections "$prefix/probe.o" "${objects[@]}" \
        "$osg/build-host/lib/libosgUtil.a" "$osg/build-host/lib/libosg.a" \
        "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$prefix/probe"
    ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=halt_on_error=1 "$prefix/probe" > "$prefix/probe.log"
done
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, source, out = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root/'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
checked={}
def check(path, expected=None):
    p=Path(path).resolve(strict=True); h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert expected is None or h == expected,str(p)
    checked[str(p)]=h; return p
for p,h in json.loads(check(out/'input-hashes.json').read_bytes()).items(): check(p,h)
for variant,enabled in (('control',0),('candidate',1)):
    prefix=out/variant
    for name in ('OsgRenderLeafBridge','OsgNativeShadowHandoff','OsgResourceLowering','probe'):
        obj=check(prefix/(name+'.o')); check(str(obj)+'.d')
        for p in compiled_dependencies(obj): check(p)
    check(prefix/'probe'); log=check(prefix/'probe.log').read_text()
    assert f'WP1367_PREVIEW_BLEND_PASS candidate={enabled}' in log
check(source/'source-manifest.json')
for p in ('libosgUtil.a','libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib')/p)
check(root/'scripts/probe-preview-blend-wp1367.sh')
result=dict(work_package='WP-1367',actual_extractor=True,asan_ubsan_passed=True,
    control_rejection_reproduced=True,preview_separate_alpha_and_additive=True,ordinary_world_blending_retained=True,
    inactive_foreign_and_invalid_blends_rejected=True,gpu_rendered=False,native_built=False,physical_ps3_evidence=False,
    checked_files_sha256=checked)
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('WP1367_PREVIEW_BLEND_HOST_PASS files='+str(len(checked))+' gpu_rendered=0')
PY
