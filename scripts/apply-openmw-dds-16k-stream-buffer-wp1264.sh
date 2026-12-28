#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1264-ps3-dds-16k-stream-buffer.patch"

grep -Fq 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1264_DDS_STREAM_BUFFER schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1264 DDS stream buffer candidate is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'sPs3DdsStreamBufferBytes = 16384' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
grep -Fq 'char mBuffer[16384]' \
    "${source_root}/components/files/constrainedfilestreambuf.hpp"
printf 'WP1264_DDS_16K_STREAM_BUFFER_APPLIED source=%s\n' "${source_root}"
