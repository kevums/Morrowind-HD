#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1272-ps3-dds-logical-trace-cost.patch"

grep -Fq 'OPENMW_PS3_WP1268_SHARED_BSA_UNBUFFERED schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1272_DDS_LOGICAL_TRACE_COST schema=1' \
        "${source_root}/components/files/constrainedfilestreambuf.cpp"; then
    printf 'WP1272 DDS logical trace-cost diagnostic is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'mPs3HeaderTraceCaptured' \
    "${source_root}/components/files/constrainedfilestreambuf.hpp"
grep -Fq 'OPENMW_PS3_WP1272_DDS_LOGICAL_TRACE_COST schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
printf 'WP1272_DDS_LOGICAL_TRACE_COST_APPLIED source=%s\n' "${source_root}"
