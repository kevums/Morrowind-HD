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
g++ "${flags[@]}" -MD -MF "$output/probe.o.d" -c "$root/tests/renderer/probe_ui_observation_wp1357.cpp" -o "$output/probe.o"
for variant in control candidate; do
    source="$root/platform/ps3/osg/OsgMyGuiBridge.cpp"
    [[ "$variant" != candidate ]] || source="$source_root/platform/ps3/osg/OsgMyGuiBridge.cpp"
    g++ "${flags[@]}" -MD -MF "$output/$variant.o.d" -c "$source" -o "$output/$variant.o"
    g++ -Wl,--gc-sections "$output/probe.o" "$output/$variant.o" "$output/lowering.o" \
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
assert check(manifest['original_source']) == manifest['original_sha256']
assert check(manifest['candidate_source']) == manifest['candidate_sha256']
assert check(manifest['observer_header']) == manifest['observer_sha256']
assert check(root / 'platform/ps3/osg/OsgUiObservation.hpp') == manifest['observer_sha256']
for name in ('lowering', 'probe', 'control', 'candidate'):
    for p in compiled_dependencies(output / (name + '.o')): check(p)
    check(output / (name + '.o')); check(output / (name + '.o.d'))
for name in ('control', 'candidate'):
    check(output / name); check(output / (name + '.log'))
control = (output / 'control.log').read_text()
candidate = (output / 'candidate.log').read_text()
assert 'WP1357_HOST_OBSERVER_PASS' in control and 'WP1357_UI_' not in control
assert 'WP1357_HOST_OBSERVER_PASS' in candidate
rows = [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in candidate.splitlines() if line.startswith('OPENMW_PS3_WP1357_UI_CACHE ')]
assert len(rows) == 6 and all(row['valid'] == '1' for row in rows)
frames = {int(row['frame']): row for row in rows}
assert frames[101]['geometry_hits'] == '89' and frames[101]['capacity'] == '0'
assert frames[103]['geometry_uploads'] == frames[103]['capacity'] == '535'
assert frames[103]['geometry_hits'] == frames[103]['modified'] == '0'
assert frames[105]['modified'] == '1' and frames[105]['capacity'] == '0'
assert 'declared=0x0' in candidate and 'image_size=954x864' in candidate
check(source / 'source-manifest.json'); check(root / 'scripts/probe-ui-observation-wp1357.sh')
for p in ('libosg.a', 'libOpenThreads.a'): check(Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/build-host/lib') / p)
report = dict(work_package='WP-1357', actual_bridge_compiled=True, observer_does_not_change_draws=True,
    warm_89_array_traversal_hits=True, warm_535_distinct_array_traversal_churn_reproduced=True,
    capacity_evictions_distinguished_from_modified_arrays=True, zero_texture_declaration_does_not_break_native_image_lowering=True,
    actual_menu_cache_churn_observed=False, map_cause_established=False, gpu_rendering_tested=False,
    checked_files_sha256=checked)
(output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
print('WP1357_HOST_PROBE_PASS files=' + str(len(checked)) + ' frame_reports=6 actual_menu_churn_measured=0')
PY
