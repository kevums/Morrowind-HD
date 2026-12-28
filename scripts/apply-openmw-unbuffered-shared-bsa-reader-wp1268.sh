#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1268-ps3-unbuffered-shared-bsa-reader.patch"

grep -Fq 'OPENMW_PS3_WP1266_SMALL_DDS_STREAM_BUFFER schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1268 unbuffered shared BSA reader candidate is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'void setUnbuffered(Handle handle)' "${source_root}/components/platform/file.hpp"
grep -Fq 'std::setvbuf(nativeHandle, nullptr, _IONBF, 0)' \
    "${source_root}/components/platform/filestdio.cpp"
grep -Fq 'File::setUnbuffered(mFile);' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1268_UNBUFFERED_SHARED_BSA_READER_APPLIED source=%s\n' "${source_root}"
