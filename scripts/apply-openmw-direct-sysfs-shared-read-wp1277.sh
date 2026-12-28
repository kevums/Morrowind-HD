#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1277-ps3-direct-sysfs-shared-read.patch"

grep -Fq 'OPENMW_PS3_WP1275_DDS_HEADER_SHARED_PHASE schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1277 direct sysFs shared-read diagnostic is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'sysFsLseek(' "${source_root}/components/platform/filestdio.cpp"
grep -Fq 'sysFsRead(' "${source_root}/components/platform/filestdio.cpp"
grep -Fq 'OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1277_DIRECT_SYSFS_SHARED_READ_APPLIED source=%s\n' "${source_root}"
