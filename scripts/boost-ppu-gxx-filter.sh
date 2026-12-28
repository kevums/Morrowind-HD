#!/usr/bin/env bash
set -euo pipefail

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

arguments=()
for argument in "$@"; do
    if [[ "${argument}" != "-pthread" ]]; then
        arguments+=("${argument}")
    fi
done

exec "${PS3DEV}/ppu/bin/ppu-g++" "${arguments[@]}"
