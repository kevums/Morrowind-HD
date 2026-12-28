#!/usr/bin/env bash
set -euo pipefail

source_root="$(realpath "${1:?usage: $0 OPENMW_SOURCE_ROOT}")"
patch_file="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)/overlays/openmw-0.51.0/wp1262-ps3-dds-read-phase-activation.patch"

grep -Fq 'OPENMW_PS3_WP1228_IMAGE_LOAD_PHASE schema=1' \
    "${source_root}/components/resource/scenemanager.cpp"
if grep -Fq 'openmwPs3BeginDdsReadTiming' "${source_root}/components/nifosg/nifloader.cpp"; then
    printf 'WP1262 DDS read phase activation is already active\n' >&2
    exit 1
fi
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'Ps3DdsReadTimingScope' "${source_root}/components/nifosg/nifloader.cpp"
grep -Fq 'ps3OsgTiming.mSample = ps3DistantSample' \
    "${source_root}/components/resource/scenemanager.cpp"
printf 'WP1262_DDS_READ_PHASE_ACTIVATION_APPLIED source=%s\n' "${source_root}"
