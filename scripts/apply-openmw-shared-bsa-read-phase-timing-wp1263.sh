#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1263-ps3-shared-bsa-read-phase-timing.patch"

grep -Fq 'OPENMW_PS3_WP1254_SHARED_READER schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1263_SHARED_READ_PHASE schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1263 shared BSA read phase timing is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'mPs3Route, 1u' "${source_root}/components/files/constrainedfilestreambuf.cpp"
grep -Fq 'mPs3Route, 2u' "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1263_SHARED_BSA_READ_PHASE_TIMING_APPLIED source=%s\n' "${source_root}"
