#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1261-ps3-fused-nif-little-endian-read-after-wp1259.patch"

grep -Fq 'OPENMW_PS3_WP1259_NIF_BUFFER_PHASE schema=1' \
    "${source_root}/components/resource/scenemanager.cpp"
git -C "${source_root}" apply --recount --check "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
grep -Fq 'readLittleEndian32' "${source_root}/components/files/memorystream.hpp"
grep -Fq 'OPENMW_PS3_WP1261_NIF_FUSED_LE_READ schema=1' \
    "${source_root}/components/resource/scenemanager.cpp"
printf 'OPENMW_PS3_WP1261_FUSED_NIF_LITTLE_ENDIAN_READ_TIMING applied=1\n'
