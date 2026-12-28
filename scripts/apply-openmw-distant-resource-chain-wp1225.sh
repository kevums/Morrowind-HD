#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
marker='OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN'
if grep -Fq "${marker}" "${source_root}/components/resource/scenemanager.cpp"; then
    printf 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN already_applied=1\n'
    exit 0
fi
git -C "${source_root}" apply --recount --unidiff-zero \
    "${root}/overlays/openmw-0.51.0/wp1225-ps3-distant-resource-chain-timing.patch"
grep -Fq "${marker}" "${source_root}/components/resource/scenemanager.cpp"
printf 'OPENMW_PS3_WP1225_DISTANT_RESOURCE_CHAIN applied=1\n'
