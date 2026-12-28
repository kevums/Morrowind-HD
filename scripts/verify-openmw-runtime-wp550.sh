#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_OPENMW_SOURCE_DIR:?Set the cumulatively patched OpenMW source directory}"
: "${OPENMW_PS3_OPENMW_BUILD_DIR:?Set the configured OpenMW build directory}"
: "${OPENMW_PS3_SQLITE_LIBRARY:?Set the minimal-TOC SQLite archive}"
: "${OPENMW_PS3_PNG_LIBRARY:?Set the minimal-TOC libpng archive}"
: "${OPENMW_PS3_FFMPEG_PREFIX:?Set the minimal-TOC FFmpeg prefix}"

source_dir="$(realpath "${OPENMW_PS3_OPENMW_SOURCE_DIR}")"
build_dir="$(realpath "${OPENMW_PS3_OPENMW_BUILD_DIR}")"
sqlite_library="$(realpath "${OPENMW_PS3_SQLITE_LIBRARY}")"
png_library="$(realpath "${OPENMW_PS3_PNG_LIBRARY}")"
ffmpeg_prefix="$(realpath "${OPENMW_PS3_FFMPEG_PREFIX}")"
elf="${build_dir}/openmw"
cache="${build_dir}/CMakeCache.txt"
ninja="${build_dir}/build.ninja"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"
for required in "${elf}" "${cache}" "${ninja}" "${sqlite_library}" \
        "${png_library}"; do
    [[ -s "${required}" ]] || {
        printf 'Missing WP-550 runtime input: %s\n' "${required}" >&2
        exit 1
    }
done
ffmpeg_archives=(
    "${ffmpeg_prefix}/lib/libavformat.a"
    "${ffmpeg_prefix}/lib/libavcodec.a"
    "${ffmpeg_prefix}/lib/libavutil.a"
    "${ffmpeg_prefix}/lib/libswscale.a"
    "${ffmpeg_prefix}/lib/libswresample.a"
)
for archive in "${ffmpeg_archives[@]}"; do
    [[ -s "${archive}" ]]
done

git -C "${source_dir}" apply --reverse --check \
    "${root}/overlays/openmw-0.51.0/wp550-ps3-temp-directory.patch"
git -C "${source_dir}" apply --reverse --check \
    "${root}/overlays/openmw-0.51.0/wp550-ps3-runtime-paths.patch"
for setting in \
        'BINDIR:PATH=/app_home' \
        'DATADIR:PATH=/app_home/openmw' \
        'GLOBAL_CONFIG_PATH:PATH=/app_home' \
        'GLOBAL_DATA_PATH:PATH=/app_home' \
        'OPENMW_RESOURCE_FILES:PATH=/app_home/openmw/resources' \
        'SYSCONFDIR:PATH=/app_home/openmw' \
        'OPENMW_PS3_PREGAME_AUTOMATION:UNINITIALIZED=OFF'; do
    grep -Fxq "${setting}" "${cache}"
done
grep -Fq -- '-Wl,--no-multi-toc' "${ninja}"

python3 "${root}/tools/audit_ppu_archive_toc.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" \
    --max-toc-bytes 8 \
    --require-toc1 \
    "${sqlite_library}" "${png_library}" "${ffmpeg_archives[@]}"

"${PS3DEV}/ppu/bin/ppu-readelf" -h "${elf}" \
    | grep -Fq 'Machine:                           PowerPC64'
got_size_hex="$("${PS3DEV}/ppu/bin/ppu-readelf" -SW "${elf}" \
    | awk '$2 == ".got" { print $6 }')"
[[ "${got_size_hex}" =~ ^[[:xdigit:]]+$ ]]
(( 16#${got_size_hex} < 65536 )) || {
    printf 'OpenMW .got exceeds the single-TOC limit: 0x%s\n' \
        "${got_size_hex}" >&2
    exit 1
}
"${PS3DEV}/ppu/bin/ppu-nm" -C "${elf}" \
    | grep -F ' T OpenMWPS3::GameShell::begin()' >/dev/null

for runtime_file in defaults.bin openmw.cfg resources/version; do
    [[ -s "${build_dir}/${runtime_file}" ]]
done
grep -Fxq 'resources=./resources' "${build_dir}/openmw.cfg"
grep -Fxq 'data=./resources/vfs-mw' "${build_dir}/openmw.cfg"
resource_files="$(find "${build_dir}/resources" -type f | wc -l)"
[[ "${resource_files}" -ge 300 ]]

printf 'WP550_OPENMW_RUNTIME verified=1 got_bytes=%d resource_files=%d automation=off\n' \
    "$((16#${got_size_hex}))" "${resource_files}"
sha256sum "${elf}" "${sqlite_library}" "${png_library}" \
    "${ffmpeg_archives[@]}"
