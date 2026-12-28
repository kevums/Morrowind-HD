#!/usr/bin/env bash
set -euo pipefail
root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="$(realpath "${root}/overlays/openmw-0.51.0/wp1230-ps3-constrained-stream-bulk-read.patch")"
cd "${source_root}"
git apply --check --recount "${patch_file}"
git apply --recount "${patch_file}"
printf 'OPENMW_PS3_WP1230_CONSTRAINED_STREAM_BULK_READ applied=1\n'
