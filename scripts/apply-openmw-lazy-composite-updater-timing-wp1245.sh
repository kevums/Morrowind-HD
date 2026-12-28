#!/usr/bin/env bash
set -euo pipefail
repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1245-ps3-lazy-composite-updater-timing.patch"
git -C "${source_root}" apply --check --recount "${patch_file}"
git -C "${source_root}" apply --recount "${patch_file}"
printf 'WP1245_LAZY_COMPOSITE_UPDATER_TIMING applied=1 source=%s\n' "${source_root}"
