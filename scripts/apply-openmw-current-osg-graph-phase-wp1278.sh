#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1278-ps3-current-osg-graph-phase.patch"

grep -Fq 'OPENMW_PS3_WP1277_DIRECT_SYSFS_SHARED_READ schema=1' \
    "${source_root}/components/files/constrainedfilestreambuf.cpp"
if grep -Fq 'OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE schema=1' \
        "${source_root}/components/nifosg/nifloader.cpp"; then
    printf 'WP1278 current OSG graph phase diagnostic is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'OPENMW_PS3_WP1278_CURRENT_OSG_GRAPH_PHASE schema=1' \
    "${source_root}/components/nifosg/nifloader.cpp"
printf 'WP1278_CURRENT_OSG_GRAPH_PHASE_APPLIED source=%s\n' "${source_root}"
