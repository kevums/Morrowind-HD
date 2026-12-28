#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
source="/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source"
output="${root}/artifacts/diagnostics/wp1296-dialogue-handoff-host-v2"
[[ ! -e "${output}" ]] || { printf 'WP1296 host output exists\n' >&2; exit 1; }
mkdir -p "${output}/source/components/esm3" "${output}/source/apps/openmw/mwscript"
cp "${source}/components/esm3/infoorder.hpp" "${output}/source/components/esm3/"
cp "${source}/apps/openmw/mwscript/dialogueextensions.cpp" "${output}/source/apps/openmw/mwscript/"
git -C "${root}" apply --check --recount --directory="${output#${root}/}/source" "${root}/overlays/openmw-0.51.0/wp1296-ps3-dialogue-info-handoff.patch"
git -C "${root}" apply --recount --directory="${output#${root}/}/source" "${root}/overlays/openmw-0.51.0/wp1296-ps3-dialogue-info-handoff.patch"
grep -Fq 'WP1296: finalized dialogue' "${output}/source/components/esm3/infoorder.hpp"
for variant in control transfer; do
    defines=()
    [[ "${variant}" != transfer ]] || defines=(-D__PSL1GHT__)
    c++ -std=c++20 -O2 -I"${output}/source" -I"${source}" "${defines[@]}" \
        "${root}/tests/content/test_wp1296_dialogue_handoff.cpp" -o "${output}/test-${variant}"
    "${output}/test-${variant}" | tee "${output}/${variant}.json"
done
