#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1153-ps3-direct-fprintf-traces.patch")"

if grep -Fq 'OpenMW-WP1153' "${source_root}/apps/openmw/main.cpp"; then
    printf 'WP1153_OPENMW_DIRECT_FPRINTF_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

grep -Fq 'OpenMW-WP1151' "${source_root}/apps/openmw/main.cpp" || {
    printf 'WP1153 requires the cumulative WP1151 OpenMW source\n' >&2
    exit 1
}
grep -Fq 'parseOptionsBatchVariant() < 1149' \
    "${source_root}/components/settings/settings.cpp" || {
    printf 'WP1153 settings predecessor marker is missing\n' >&2
    exit 1
}

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'OpenMW-WP1153' "${source_root}/apps/openmw/main.cpp"
printf 'WP1153_OPENMW_DIRECT_FPRINTF_APPLIED source=%s\n' "${source_root}"
