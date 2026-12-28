#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 4 || $# -gt 6 ]]; then
    echo "usage: $0 OPENMW_RUNTIME DATA_FILES PRELOAD_SO OUTPUT_DIRECTORY [DURATION_SECONDS] [interior|exterior]" >&2
    exit 2
fi

runtime="$(realpath "$1")"
data="$(realpath "$2")"
preload="$(realpath "$3")"
output="$(realpath -m "$4")"
duration="${5:-15}"
scene="${6:-interior}"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case "$scene" in
    interior)
        capture_stem="census-office"
        start_cell="Seyda Neen, Census and Excise Office"
        fixture_script="$repo/tests/renderer/fixtures/wp110-interior.omwscripts"
        ;;
    exterior)
        capture_stem="seyda-neen-exterior"
        start_cell="Seyda Neen"
        fixture_script="$repo/tests/renderer/fixtures/wp110-exterior.omwscripts"
        ;;
    *)
        echo "scene must be interior or exterior" >&2
        exit 2
        ;;
esac
capture="$output/$capture_stem-live-cull.json"
fixture="$output/$capture_stem-live-world.bin"
invocations="$output/$capture_stem-live-cull-invocations.json"
shadow_prefix="$output/$capture_stem-live-shadow"
shadow_delta="$shadow_prefix-pair.json"
stdout_log="$output/openmw.stdout.log"
stderr_log="$output/openmw.stderr.log"
session="$output/user-data"
config="$session/config"

if [[ ! "$duration" =~ ^[0-9]+$ || "$duration" -lt 5 || "$duration" -gt 60 ]]; then
    echo "duration must be an integer from 5 through 60 seconds" >&2
    exit 2
fi
for required in \
    "$runtime/openmw.x86_64" \
    "$runtime/resources" \
    "$preload" \
    "$data/Morrowind.esm" \
    "$data/Tribunal.esm" \
    "$data/Bloodmoon.esm" \
    "$repo/tests/renderer/fixtures/wp110-mono/settings.cfg" \
    "$fixture_script"; do
    if [[ ! -e "$required" ]]; then
        echo "missing required live-cull input: $required" >&2
        exit 1
    fi
done
if [[ -e "$capture" ]]; then
    echo "refusing to overwrite live-cull evidence: $capture" >&2
    exit 1
fi
if [[ -e "$fixture" ]]; then
    echo "refusing to overwrite cache-only world fixture: $fixture" >&2
    exit 1
fi
if [[ -e "$invocations" ]]; then
    echo "refusing to overwrite callback census: $invocations" >&2
    exit 1
fi

mkdir -p "$config"
cp "$repo/tests/renderer/fixtures/wp110-mono/settings.cfg" "$config/settings.cfg"
preload_runtime="$(mktemp --suffix=.openmw-ps3-live-cull.so)"
trap 'rm -f -- "$preload_runtime"' EXIT
cp "$preload" "$preload_runtime"

set +e
(
    cd "$runtime"
    timeout --signal=INT --kill-after=5s "${duration}s" env \
        LD_LIBRARY_PATH="$runtime/lib" \
        LD_PRELOAD="$preload_runtime" \
        OSG_LIBRARY_PATH="$runtime/lib/osgPlugins-3.6.5" \
        OPENMW_DONT_PRECOMPILE=1 \
        OPENMW_PS3_CULL_CAPTURE="$capture" \
        OPENMW_PS3_CULL_FIXTURE="$fixture" \
        OPENMW_PS3_CULL_INVOCATIONS="$invocations" \
        OPENMW_PS3_CULL_SHADOW_PREFIX="$shadow_prefix" \
        ./openmw.x86_64 \
        --config "$config" \
        --user-data "$session" \
        --resources "$runtime/resources" \
        --data "$data" \
        --fallback-archive Morrowind.bsa \
        --fallback-archive Tribunal.bsa \
        --fallback-archive Bloodmoon.bsa \
        --content Morrowind.esm \
        --content Tribunal.esm \
        --content Bloodmoon.esm \
        --start "$start_cell" \
        --script-run "$fixture_script" \
        --skip-menu --no-sound
) >"$stdout_log" 2>"$stderr_log"
status=$?
set -e

if [[ $status -ne 0 && $status -ne 124 && $status -ne 130 && $status -ne 137 ]]; then
    echo "OpenMW live-cull process failed with status $status" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
if ! grep -q '^OPENMW_PS3_LIVE_CULL_INSTALLED ' "$stderr_log"; then
    echo "preload probe did not report scene-root installation" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
if [[ ! -s "$capture" ]]; then
    echo "live OpenMW process did not produce cull evidence" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
if [[ ! -s "$fixture" ]]; then
    echo "live OpenMW process did not produce the cache-only world fixture" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
if [[ ! -s "$invocations" ]]; then
    echo "live OpenMW process did not produce the bounded callback census" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
python3 -m json.tool "$capture" >/dev/null
python3 -m json.tool "$invocations" >/dev/null
shopt -s nullglob
shadow_fixtures=("$shadow_prefix"-*.bin)
shopt -u nullglob
if [[ "$scene" == exterior && ${#shadow_fixtures[@]} -eq 0 ]]; then
    echo "live exterior capture did not produce a shadow-caster fixture" >&2
    tail -40 "$stderr_log" >&2
    exit 1
fi
delta_files=()
if [[ ${#shadow_fixtures[@]} -eq 2 ]]; then
    python3 "$repo/tools/analyze_shadow_capture_pair.py" \
        "${shadow_fixtures[0]}" "${shadow_fixtures[1]}" --output "$shadow_delta"
    python3 -m json.tool "$shadow_delta" >/dev/null
    delta_files+=("$shadow_delta")
fi
sha256sum "$capture" "$fixture" "$invocations" \
    "${shadow_fixtures[@]}" "${delta_files[@]}" "$preload"
