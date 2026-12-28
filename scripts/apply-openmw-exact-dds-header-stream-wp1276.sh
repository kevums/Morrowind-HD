#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1276-ps3-exact-dds-header-stream.patch"

grep -Fq 'OPENMW_PS3_WP1275_DDS_HEADER_SHARED_PHASE schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1276_EXACT_DDS_HEADER_STREAM schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1276 exact DDS header stream diagnostic is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'sPs3ExactDdsHeaderBytes = 128' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
grep -Fq 'OPENMW_PS3_WP1276_EXACT_DDS_HEADER_STREAM schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1276_EXACT_DDS_HEADER_STREAM_APPLIED source=%s\n' "${source_root}"
