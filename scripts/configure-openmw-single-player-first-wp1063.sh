#!/usr/bin/env bash
set -euo pipefail

: "${OPENMW_PS3_OPENMW_SOURCE:?Set OPENMW_PS3_OPENMW_SOURCE to the active OpenMW source tree}"
: "${OPENMW_PS3_OPENMW_BUILD:?Set OPENMW_PS3_OPENMW_BUILD to the Cell build tree}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PSL1GHT:?PSL1GHT must point at the pinned PSL1GHT root}"

source_root="$(realpath "${OPENMW_PS3_OPENMW_SOURCE}")"
build_root="$(realpath "${OPENMW_PS3_OPENMW_BUILD}")"
cmake -S "${source_root}" -B "${build_root}" \
  -DOPENMW_PS3_TES3MP_GAME_SHELL=OFF

grep -q '^OPENMW_PS3_TES3MP_GAME_SHELL:BOOL=OFF$' \
  "${build_root}/CMakeCache.txt"
printf 'WP1063_SINGLE_PLAYER_FIRST_CONFIGURED build=%s\n' "${build_root}"
