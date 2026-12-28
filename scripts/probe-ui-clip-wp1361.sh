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
    prefix="$root/artifacts/diagnostics/wp1359-ui-capacity-source-v1/candidate"
    enabled=0
    if [[ "$variant" == candidate ]]; then prefix="$source_root"; enabled=1; fi
    for part in probe bridge; do
        source="$root/tests/renderer/probe_ui_clip_wp1361.cpp"
        [[ "$part" != bridge ]] || source="$prefix/platform/ps3/osg/OsgMyGuiBridge.cpp"
        g++ -I"$prefix" "${flags[@]}" -DWP1361_CLIP_CANDIDATE="$enabled" \
            -MD -MF "$output/$variant-$part.o.d" -c "$source" -o "$output/$variant-$part.o"
    done
    g++ -Wl,--gc-sections "$output/$variant-probe.o" "$output/$variant-bridge.o" "$output/lowering.o" \
        "$osg/build-host/lib/libosg.a" "$osg/build-host/lib/libOpenThreads.a" -lGL -pthread -ldl -o "$output/$variant"
    "$output/$variant" > "$output/$variant.log"
done
python3 - "$root" "$source_root" "$output" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, source, output = (Path(p).resolve() for p in sys.argv[1:])
sys.path.insert(0, str(root / 'tools'))
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_ui_clip_wp1361 import transform
checked = {}
def check(path):
    p = Path(path).resolve(strict=True); h = hashlib.sha256(p.read_bytes()).hexdigest(); checked[str(p)] = h; return h
manifest = json.loads((source / 'source-manifest.json').read_bytes())
for role in ('original_source','candidate_source','capacity_header','clip_header'):
    hash_role = role.replace('_source','').replace('_header','') + '_sha256'
    if role.endswith('_header'): hash_role = role + '_sha256'
    assert check(manifest[role]) == manifest[hash_role]
assert transform(Path(manifest['original_source']).read_text()) == Path(manifest['candidate_source']).read_text()
for name in ('lowering','control-probe','control-bridge','candidate-probe','candidate-bridge'):
    for p in compiled_dependencies(output / (name + '.o')): check(p)
    check(output / (name + '.o')); check(output / (name + '.o.d'))
for name, enabled in [('control', 0), ('candidate', 1)]:
    check(output / name); check(output / (name + '.log'))
    assert f'WP1361_UI_CLIP_HOST_PASS candidate={enabled}' in (output / (name + '.log')).read_text()
shader = root / 'platform/ps3/shader_pack/sources/ui_textured.vcg'
check(shader)
assert 'clipPosition = float4(position.xyz, 1.0);' in shader.read_text()
check(source / 'source-manifest.json'); check(root / 'scripts/probe-ui-clip-wp1361.sh')
for p in ('libosg.a','libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib') / p)
report = dict(work_package='WP-1361', actual_bridge_compiled=True, offscreen_upload_and_draw_avoided=True,
    reentry_uses_current_vertices=True, partial_and_clip_edge_draws_preserved=True,
    input_bounds_checked=True, all_resources_released=True, gpu_rendering_tested=False,
    checked_files_sha256=checked)
(output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('WP1361_HOST_PROBE_PASS files=%d offscreen_upload_and_draw_avoided=1' % len(checked))
PY
