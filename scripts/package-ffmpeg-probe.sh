#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
build_dir="${OPENMW_PS3_FFMPEG_BUILD_DIR:-${root}/build/wp410-contract-ppu}"
stage_dir="${OPENMW_PS3_FFMPEG_STAGE_DIR:-${root}/build/wp410-contract-rpcs3}"
bink="${OPENMW_PS3_FFMPEG_BINK_PATH:?OPENMW_PS3_FFMPEG_BINK_PATH is required}"
mp3="${OPENMW_PS3_FFMPEG_MP3_PATH:?OPENMW_PS3_FFMPEG_MP3_PATH is required}"
wav="${OPENMW_PS3_FFMPEG_WAV_PATH:?OPENMW_PS3_FFMPEG_WAV_PATH is required}"
elf="${build_dir}/platform/ps3/deps/openmw_ps3_ffmpeg_probe.elf"
linked_elf="${stage_dir}/openmw_ps3_ffmpeg_probe.elf"
usrdir="${stage_dir}/USRDIR"
eboot="${usrdir}/EBOOT.BIN"
content_id="UP0001-OMWP00001_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

stage_dir="$(realpath -m "${stage_dir}")"
case "${stage_dir}" in
  "${root}"/build/*) ;;
  *) printf 'FFmpeg stage must stay below %s/build: %s\n' "${root}" "${stage_dir}" >&2; exit 1 ;;
esac
for required in "${elf}" "${bink}" "${mp3}" "${wav}"; do
  [[ -f "${required}" ]] || { printf 'Missing WP-410 input: %s\n' "${required}" >&2; exit 1; }
done

mkdir -p "${usrdir}"
cp "${elf}" "${linked_elf}"
cp "${bink}" "${usrdir}/wp410-video.bik"
cp "${mp3}" "${usrdir}/wp410-audio.mp3"
cp "${wav}" "${usrdir}/wp410-audio.wav"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum \
    "${elf}" \
    "${linked_elf}" \
    "${eboot}" \
    "${usrdir}/wp410-video.bik" \
    "${usrdir}/wp410-audio.mp3" \
    "${usrdir}/wp410-audio.wav"
printf 'RPCS3-ready WP-410 EBOOT: %s\n' "${eboot}"
printf 'RPCS3-ready WP-410 media: %s\n' "${usrdir}"
