#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "usage: $0 ZLIB_1_2_11_SOURCE [OUTPUT_ARCHIVE]" >&2
    exit 2
fi
: "${PS3DEV:?PS3DEV must identify the pinned GCC 13 PS3 toolchain}"

source_dir="$(realpath "$1")"
output="${2:-${XDG_CACHE_HOME:-${HOME}/.cache}/openmw-ps3/wp510-zlib-minimal-toc/lib/libz.a}"
output="$(realpath -m "${output}")"
object_dir="${output}.objects"

grep -Fq '#define ZLIB_VERSION "1.2.11"' "${source_dir}/zlib.h"
mkdir -p "$(dirname "${output}")" "${object_dir}"

sources=(
    adler32.c crc32.c deflate.c infback.c inffast.c inflate.c
    inftrees.c trees.c zutil.c compress.c uncompr.c gzclose.c
    gzlib.c gzread.c gzwrite.c
)
objects=()
for source in "${sources[@]}"; do
    object="${object_dir}/${source%.c}.o"
    objects+=("${object}")
    "${PS3DEV}/ppu/bin/ppu-gcc" \
        -mcpu=cell -mhard-float -fmodulo-sched -mminimal-toc \
        -O2 -DNDEBUG -DHAVE_UNISTD_H -ffunction-sections -fdata-sections \
        -I"${source_dir}" -c "${source_dir}/${source}" -o "${object}"
done
"${PS3DEV}/ppu/bin/ppu-ar" rcs "${output}" "${objects[@]}"
"${PS3DEV}/ppu/bin/ppu-ranlib" "${output}"

[[ -s "${output}" ]]
"${PS3DEV}/ppu/bin/ppu-nm" "${output}" | grep -F ' D inflate' >/dev/null
"${PS3DEV}/ppu/bin/ppu-nm" "${output}" | grep -F ' D deflate' >/dev/null
sha256sum "${output}"
printf 'WP-510 minimal-TOC zlib archive: %s\n' "${output}"
