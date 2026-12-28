#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
version="6.1.6"
archive="${root}/vendor-cache/ffmpeg-${version}.tar.xz"
signature="${root}/vendor-cache/ffmpeg-${version}.tar.xz.asc"
release_key="${root}/vendor-cache/ffmpeg-devel.asc"
archive_url="https://ffmpeg.org/releases/ffmpeg-${version}.tar.xz"
signature_url="${archive_url}.asc"
release_key_url="https://ffmpeg.org/ffmpeg-devel.asc"
archive_bytes="10497884"
archive_sha256="d4fcb164028dd3beee5d92c0ac72e46aac6973c75ea12dc14de07bf8f407370a"
archive_sha512="3fdc98fb582d8ffc537848277e603917920d300a91b095a87190f89d8a6ba6f0d3e6a76172393662a38a26a58b42da0bd4843c2bd3d990ebf136b7b7084d5864"
release_fingerprint="FCF986EA15E6E293A5644F10B4322F04D67658D8"
expected_semantic_hash="04ec2db3328675a9"
data_root="${OPENMW_PS3_DATA_ROOT:?OPENMW_PS3_DATA_ROOT must point at Morrowind/Data Files}"
bink="${OPENMW_PS3_FFMPEG_BINK_PATH:-${data_root}/Video/bm_werewolf2.bik}"
mp3="${OPENMW_PS3_FFMPEG_MP3_PATH:-${data_root}/Sound/Vo/a/f/Atk_AF001.mp3}"
wav="${OPENMW_PS3_FFMPEG_WAV_PATH:-${data_root}/Sound/Fx/bm_pipe00.wav}"
bink_sha256="ec22a3a97fda2ede6411b6b45f0e08673ff8845bc9f2d70dcd8ab3822ac0483b"
mp3_sha256="bbdc5ada7d978b76b460f3c844abf35b8482ec3dceabbce01d16e5936ad31503"
wav_sha256="972ac443d8160b5c1794d1b67372ac70381b32658a8e4b8df60766ad593c42f8"
work_root="${OPENMW_PS3_FFMPEG_WORK_ROOT:-${XDG_CACHE_HOME:-/tmp}/openmw-ps3/wp410-ffmpeg-${version}}"
source_root="${work_root}/source"
source_dir="${source_root}/ffmpeg-${version}"
overlay="${root}/overlays/ffmpeg-${version}/wp410-bounded-tx-tables.patch"
host_build="${work_root}/build-host"
host_prefix="${work_root}/prefix-host"
ppu_build="${work_root}/build-ppu"
ppu_prefix="${work_root}/prefix-ppu"
host_contract_build="${work_root}/contract-host"
ppu_contract_build="${work_root}/contract-ppu"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export PATH="${PS3DEV}/ppu/bin:${PS3DEV}/bin:${PATH}"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json"

if [[ "${work_root}" == *' '* ]]; then
    printf 'WP-410 work root must not contain spaces: %s\n' "${work_root}" >&2
    exit 2
fi

for fixture in "${bink}" "${mp3}" "${wav}"; do
    [[ -f "${fixture}" ]] || { printf 'Missing owned media fixture: %s\n' "${fixture}" >&2; exit 1; }
done
printf '%s  %s\n' "${bink_sha256}" "${bink}" | sha256sum --check --status
printf '%s  %s\n' "${mp3_sha256}" "${mp3}" | sha256sum --check --status
printf '%s  %s\n' "${wav_sha256}" "${wav}" | sha256sum --check --status

mkdir -p "${root}/vendor-cache" "${work_root}"
[[ -f "${archive}" ]] || curl --fail --location --output "${archive}" "${archive_url}"
[[ -f "${signature}" ]] || curl --fail --location --output "${signature}" "${signature_url}"
[[ -f "${release_key}" ]] || curl --fail --location --output "${release_key}" "${release_key_url}"
[[ "$(stat --format='%s' "${archive}")" == "${archive_bytes}" ]] || {
    printf 'Unexpected FFmpeg archive size: %s\n' "${archive}" >&2
    exit 1
}
printf '%s  %s\n' "${archive_sha256}" "${archive}" | sha256sum --check --status
printf '%s  %s\n' "${archive_sha512}" "${archive}" | sha512sum --check --status

gnupg_home="${work_root}/gnupg"
mkdir -p "${gnupg_home}"
chmod 700 "${gnupg_home}"
GNUPGHOME="${gnupg_home}" gpg --batch --quiet --import "${release_key}"
fingerprints="$(GNUPGHOME="${gnupg_home}" gpg --batch --with-colons \
    --fingerprint | awk -F: '$1 == "fpr" { print $10 }')"
grep -Fxq "${release_fingerprint}" <<< "${fingerprints}" || {
    printf 'FFmpeg release key fingerprint mismatch\n' >&2
    exit 1
}
GNUPGHOME="${gnupg_home}" gpg --batch --verify "${signature}" "${archive}" \
    2>&1 | tee "${work_root}/signature-verification.txt"

if [[ ! -f "${source_dir}/configure" ]]; then
    mkdir -p "${source_root}"
    cmake -E chdir "${source_root}" cmake -E tar xf "${archive}"
fi
if patch --dry-run --fuzz=0 -d "${source_dir}" -p1 < "${overlay}" >/dev/null; then
    patch --fuzz=0 -d "${source_dir}" -p1 < "${overlay}"
elif patch -R --dry-run --fuzz=0 -d "${source_dir}" -p1 < "${overlay}" >/dev/null; then
    printf 'WP-410 FFmpeg overlay already applied\n'
else
    printf 'FFmpeg source does not match the pinned zero-fuzz overlay\n' >&2
    exit 1
fi

repo_alias="${work_root}/repo"
if [[ -L "${repo_alias}" ]]; then
    [[ "$(realpath "${repo_alias}")" == "${root}" ]] || {
        printf 'WP-410 repository alias points elsewhere: %s\n' "${repo_alias}" >&2
        exit 2
    }
elif [[ -e "${repo_alias}" ]]; then
    printf 'Refusing non-symlink repository alias: %s\n' "${repo_alias}" >&2
    exit 2
else
    ln -s "${root}" "${repo_alias}"
fi

common_config=(
    --disable-shared
    --enable-static
    --disable-programs
    --disable-doc
    --disable-debug
    --disable-network
    --disable-autodetect
    --disable-everything
    --disable-avdevice
    --disable-avfilter
    --disable-postproc
    --disable-asm
    --disable-pthreads
    --disable-w32threads
    --disable-os2threads
    --disable-runtime-cpudetect
    --disable-symver
    --disable-iconv
    --enable-small
    --optflags=-O2
    --enable-avcodec
    --enable-avformat
    --enable-avutil
    --enable-swscale
    --enable-swresample
    --enable-decoder=bink
    --enable-decoder=binkaudio_dct
    --enable-decoder=mp3
    --enable-decoder=pcm_s16le
    --enable-demuxer=bink
    --enable-demuxer=mp3
    --enable-demuxer=wav
    --enable-parser=mpegaudio
)

mkdir -p "${host_build}"
(
    cd "${host_build}"
    "${source_dir}/configure" \
        --prefix="${host_prefix}" \
        "${common_config[@]}" \
        --extra-cflags='-O2 -ffunction-sections -fdata-sections' \
        --extra-ldflags='-Wl,--gc-sections'
    make --jobs="${jobs}"
    make install
) | tee "${work_root}/build-host.log"

mkdir -p "${ppu_build}"
(
    cd "${ppu_build}"
    "${source_dir}/configure" \
        --prefix="${ppu_prefix}" \
        --enable-cross-compile \
        --target-os=none \
        --arch=ppc64 \
        --cpu=cell \
        --cross-prefix=ppu- \
        --cc=ppu-gcc \
        --cxx=ppu-g++ \
        --ar=ppu-ar \
        --ranlib=ppu-ranlib \
        --nm=ppu-nm \
        --strip=ppu-strip \
        "${common_config[@]}" \
        --extra-cflags='-mcpu=cell -mhard-float -ffunction-sections -fdata-sections -mminimal-toc' \
        --extra-ldflags='-Wl,--gc-sections'
    make --jobs="${jobs}"
    make install
) | tee "${work_root}/build-ppu.log"

for build in "${host_build}" "${ppu_build}"; do
    grep -Fq 'License: LGPL version 2.1 or later' "${work_root}/build-$(basename "${build}" | sed 's/build-//').log"
    grep -Fq '#define CONFIG_SMALL 1' "${build}/config.h"
    grep -Fq '#define CONFIG_BINK_DECODER 1' "${build}/config_components.h"
    grep -Fq '#define CONFIG_BINKAUDIO_DCT_DECODER 1' "${build}/config_components.h"
    grep -Fq '#define CONFIG_MP3_DECODER 1' "${build}/config_components.h"
    grep -Fq '#define CONFIG_PCM_S16LE_DECODER 1' "${build}/config_components.h"
done
grep -Fq '#define HAVE_BIGENDIAN 1' "${ppu_build}/config.h"
! grep -Eq -- '--enable-(gpl|nonfree)' "${ppu_build}/config.h"
python3 "${root}/tools/audit_ppu_archive_toc.py" \
    --objdump "${PS3DEV}/ppu/bin/ppu-objdump" \
    --max-toc-bytes 8 \
    --require-toc1 \
    "${ppu_prefix}/lib/libavformat.a" \
    "${ppu_prefix}/lib/libavcodec.a" \
    "${ppu_prefix}/lib/libavutil.a" \
    "${ppu_prefix}/lib/libswscale.a" \
    "${ppu_prefix}/lib/libswresample.a" \
    | tee "${work_root}/ppu-toc-audit.txt"

cmake -S "${repo_alias}" -B "${host_contract_build}" -G Ninja \
    -DBUILD_TESTING=ON \
    -DCMAKE_BUILD_TYPE=Release \
    -DOPENMW_PS3_BUILD_FFMPEG_PROBE=ON \
    -DOPENMW_PS3_FFMPEG_INCLUDE_DIR="${host_prefix}/include" \
    -DOPENMW_PS3_FFMPEG_AVFORMAT_LIBRARY="${host_prefix}/lib/libavformat.a" \
    -DOPENMW_PS3_FFMPEG_AVCODEC_LIBRARY="${host_prefix}/lib/libavcodec.a" \
    -DOPENMW_PS3_FFMPEG_AVUTIL_LIBRARY="${host_prefix}/lib/libavutil.a" \
    -DOPENMW_PS3_FFMPEG_SWSCALE_LIBRARY="${host_prefix}/lib/libswscale.a" \
    -DOPENMW_PS3_FFMPEG_SWRESAMPLE_LIBRARY="${host_prefix}/lib/libswresample.a" \
    -DOPENMW_PS3_FFMPEG_BINK_PATH="${bink}" \
    -DOPENMW_PS3_FFMPEG_MP3_PATH="${mp3}" \
    -DOPENMW_PS3_FFMPEG_WAV_PATH="${wav}"
cmake --build "${host_contract_build}" --target openmw_ps3_ffmpeg_probe --parallel
ctest --test-dir "${host_contract_build}" --output-on-failure -R '^ffmpeg_contract$'

cmake -S "${repo_alias}" -B "${ppu_contract_build}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${repo_alias}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_FFMPEG_PROBE=ON \
    -DOPENMW_PS3_FFMPEG_INCLUDE_DIR="${ppu_prefix}/include" \
    -DOPENMW_PS3_FFMPEG_AVFORMAT_LIBRARY="${ppu_prefix}/lib/libavformat.a" \
    -DOPENMW_PS3_FFMPEG_AVCODEC_LIBRARY="${ppu_prefix}/lib/libavcodec.a" \
    -DOPENMW_PS3_FFMPEG_AVUTIL_LIBRARY="${ppu_prefix}/lib/libavutil.a" \
    -DOPENMW_PS3_FFMPEG_SWSCALE_LIBRARY="${ppu_prefix}/lib/libswscale.a" \
    -DOPENMW_PS3_FFMPEG_SWRESAMPLE_LIBRARY="${ppu_prefix}/lib/libswresample.a"
cmake --build "${ppu_contract_build}" --target openmw_ps3_ffmpeg_probe --parallel

host_probe="${host_contract_build}/platform/ps3/deps/openmw_ps3_ffmpeg_probe"
ppu_probe="${ppu_contract_build}/platform/ps3/deps/openmw_ps3_ffmpeg_probe.elf"
host_result="$("${host_probe}")"
printf '%s\n' "${host_result}" | tee "${host_contract_build}/openmw_ps3_ffmpeg_probe.txt"
grep -Fq 'ffmpeg_result passed=1 version=1 bounded_tx=1' <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" \
    | tee "${ppu_contract_build}/openmw_ps3_ffmpeg_probe.size.txt"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${ppu_contract_build}/openmw_ps3_ffmpeg_probe.size.txt")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 1048576 ]] || {
    printf 'WP-410 PPU BSS exceeds the 1 MiB contract: %s\n' "${ppu_bss}" >&2
    exit 1
}

OPENMW_PS3_FFMPEG_BUILD_DIR="${ppu_contract_build}" \
OPENMW_PS3_FFMPEG_BINK_PATH="${bink}" \
OPENMW_PS3_FFMPEG_MP3_PATH="${mp3}" \
OPENMW_PS3_FFMPEG_WAV_PATH="${wav}" \
    bash "${root}/scripts/package-ffmpeg-probe.sh"

sha256sum \
    "${archive}" \
    "${overlay}" \
    "${bink}" \
    "${mp3}" \
    "${wav}" \
    "${host_prefix}/lib/libavformat.a" \
    "${host_prefix}/lib/libavcodec.a" \
    "${host_prefix}/lib/libavutil.a" \
    "${host_prefix}/lib/libswscale.a" \
    "${host_prefix}/lib/libswresample.a" \
    "${ppu_prefix}/lib/libavformat.a" \
    "${ppu_prefix}/lib/libavcodec.a" \
    "${ppu_prefix}/lib/libavutil.a" \
    "${ppu_prefix}/lib/libswscale.a" \
    "${ppu_prefix}/lib/libswresample.a" \
    "${host_probe}" \
    "${ppu_probe}" \
    | tee "${work_root}/wp410-sha256.txt"

printf '%s\n' \
    'WP-410 FFmpeg contract passed:' \
    "  source: FFmpeg ${version}, signed release verified" \
    '  profile: Bink video/DCT audio, fixed-point MP3, PCM S16LE' \
    '  transforms: explicit 2048-point maximum' \
    '  Cell archives: -mminimal-toc audited at 8 bytes maximum per .toc section' \
    "  host semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  RPCS3-ready stage: ${root}/build/wp410-contract-rpcs3"
