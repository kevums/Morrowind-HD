#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1265-ps3-dds-logical-io-trace.patch"

grep -Fq 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1265 DDS logical I/O trace is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'OPENMW_PS3_WP1265_DDS_STREAM schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
grep -Fq 'OPENMW_PS3_WP1265_DDS_LOGICAL_SEEK schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1265_DDS_LOGICAL_IO_TRACE_APPLIED source=%s\n' "${source_root}"
