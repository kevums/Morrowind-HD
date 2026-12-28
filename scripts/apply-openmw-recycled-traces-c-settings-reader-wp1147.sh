#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1147-ps3-recycled-traces-c-settings-reader.patch")"
marker="Could not open settings file through the PS3 C runtime"

if grep -Fq "${marker}" "${source_root}/components/settings/parser.cpp"; then
    grep -Fq 'OpenMW-WP1147' "${source_root}/apps/openmw/main.cpp"
    grep -Fq 'recycled_file=wp665' "${source_root}/components/settings/settings.cpp"
    printf 'WP1147_OPENMW_RECYCLED_TRACE_C_READER_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"

grep -Fq "${marker}" "${source_root}/components/settings/parser.cpp"
grep -Fq 'OpenMW-WP1147' "${source_root}/apps/openmw/main.cpp"
grep -Fq 'recycled_file=wp665' "${source_root}/components/settings/settings.cpp"
printf 'WP1147_OPENMW_RECYCLED_TRACE_C_READER_APPLIED source=%s\n' "${source_root}"
