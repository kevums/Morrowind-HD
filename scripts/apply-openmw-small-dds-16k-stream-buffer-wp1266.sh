#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1266-ps3-small-dds-16k-stream-buffer.patch"

grep -Fq 'OPENMW_PS3_WP1265_DDS_LOGICAL_READ schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1266 small DDS stream buffer candidate is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'mSize <= sPs3SmallDdsStreamBufferBytes' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
grep -Fq 'char mBuffer[16384]' \
    "${source_root}/components/files/constrainedfilestreambuf.hpp"
printf 'WP1266_SMALL_DDS_16K_STREAM_BUFFER_APPLIED source=%s\n' "${source_root}"
