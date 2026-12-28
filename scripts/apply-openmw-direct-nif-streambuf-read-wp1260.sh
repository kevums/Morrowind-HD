#!/usr/bin/env bash
set -euo pipefail

repo_root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
repo_root="$(realpath "${repo_root}")"
source_root="$(realpath "${1:-/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source}")"
patch_file="${repo_root}/overlays/openmw-0.51.0/wp1260-ps3-direct-nif-streambuf-read.patch"

git -C "${source_root}" apply --check "${patch_file}"
git -C "${source_root}" apply "${patch_file}"
grep -Fq 'ps3Buffer->sgetn' "${source_root}/components/nif/nifstream.hpp"
printf 'OPENMW_PS3_WP1260_DIRECT_NIF_STREAMBUF_READ applied=1\n'
