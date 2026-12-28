#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the cumulative OpenMW source tree}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1155-ps3-root-only-direct-trace.patch")"

if grep -Fq 'OpenMW-WP1155' "${source_root}/apps/openmw/main.cpp"; then
    printf 'WP1155_OPENMW_ROOT_ONLY_ALREADY_APPLIED source=%s\n' "${source_root}"
    exit 0
fi

grep -Fq 'OpenMW-WP1153' "${source_root}/apps/openmw/main.cpp" || {
    printf 'WP1155 requires the cumulative WP1153 OpenMW source\n' >&2
    exit 1
}
grep -Fq 'parseOptionsBatchVariant() < 1149' \
    "${source_root}/components/settings/settings.cpp" || {
    printf 'WP1155 settings predecessor marker is missing\n' >&2
    exit 1
}

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'OpenMW-WP1155' "${source_root}/apps/openmw/main.cpp"
printf 'WP1155_OPENMW_ROOT_ONLY_APPLIED source=%s\n' "${source_root}"
