#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1255-ps3-direct-prebuffer-hash.patch")"
cd "${source_root}"
git apply --check --recount --unidiff-zero "${patch_file}"
git apply --recount --unidiff-zero "${patch_file}"
printf 'OPENMW_PS3_WP1255_DIRECT_PREBUFFER_HASH applied=1 block_bytes=4096\n'
