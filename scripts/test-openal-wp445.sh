#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
cache_home="${XDG_CACHE_HOME:-${HOME}/.cache}"
work_root="${OPENMW_PS3_OPENAL_WORK_ROOT:-${cache_home}/openmw-ps3/wp445-openal-soft-1.23.1}"
download_dir="${work_root}/downloads"
archive="${download_dir}/openal-soft-1.23.1.tar.gz"
upstream_root="${work_root}/source-upstream"
upstream_source="${upstream_root}/openal-soft-1.23.1"
cell_root="${work_root}/source-cell"
cell_source="${cell_root}/openal-soft-1.23.1"
host_build="${work_root}/build-host"
ppu_build="${work_root}/build-ppu"
host_prefix="${work_root}/prefix-host"
ppu_prefix="${work_root}/prefix-ppu"
host_contract="${work_root}/contract-host"
sanitize_contract="${work_root}/contract-host-sanitize"
diagnostic_root="${work_root}/contract-host-diagnostic"
ppu_contract="${work_root}/contract-ppu"
compat_object="${work_root}/generated/globals_io_ps3.o"
overlay_dir="${root}/overlays/openal-soft-1.23.1"
overlay_patch="${overlay_dir}/wp445-cell-runtime.patch"
voice_budget_patch="${overlay_dir}/wp865-ps3-voice-budget.patch"
expected_archive_sha="dfddf3a1f61059853c625b7bb03de8433b455f2f79f89548cbcbd5edca3d4a4a"
expected_archive_bytes="840185"
expected_license_sha="d808ce217e5b611854da622b57ec29fe545584c48bc5352fae72a4b6e5074a15"
expected_semantic_hash="59262aa9933fbefc"
jobs="${JOBS:-$(nproc)}"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
export PSL1GHT="${PSL1GHT:-${PS3DEV}}"
export OPENMW_PS3_REPO_ROOT="${root}"

if [[ "${root}" == *' '* || "${work_root}" == *' '* ]]; then
    printf 'WP-445 repository and work roots must not contain spaces:\n  %s\n  %s\n' \
        "${root}" "${work_root}" >&2
    exit 2
fi
mkdir -p "${download_dir}" "${upstream_root}" "${cell_root}"

if [[ ! -s "${archive}" ]]; then
    curl --fail --location --retry 3 \
        'https://github.com/kcat/openal-soft/archive/refs/tags/1.23.1.tar.gz' \
        --output "${archive}"
fi
[[ "$(stat -c '%s' "${archive}")" == "${expected_archive_bytes}" ]]
printf '%s  %s\n' "${expected_archive_sha}" "${archive}" | \
    sha256sum --check --status

if [[ ! -d "${upstream_source}" ]]; then
    tar -xzf "${archive}" -C "${upstream_root}"
fi
[[ -f "${upstream_source}/COPYING" ]]
printf '%s  %s\n' "${expected_license_sha}" \
    "${upstream_source}/COPYING" | sha256sum --check --status
grep -Fq 'set(LIB_MAJOR_VERSION "1")' "${upstream_source}/CMakeLists.txt"
grep -Fq 'set(LIB_MINOR_VERSION "23")' "${upstream_source}/CMakeLists.txt"
grep -Fq 'set(LIB_REVISION "1")' "${upstream_source}/CMakeLists.txt"

if [[ ! -d "${cell_source}" ]]; then
    cmake -E copy_directory "${upstream_source}" "${cell_source}"
fi
cmake -E copy "${overlay_dir}/alc/backends/ps3.cpp" \
    "${cell_source}/alc/backends/ps3.cpp"
cmake -E copy "${overlay_dir}/alc/backends/ps3.h" \
    "${cell_source}/alc/backends/ps3.h"
if git -C "${cell_source}" apply --check "${overlay_patch}" 2>/dev/null; then
    git -C "${cell_source}" apply "${overlay_patch}"
elif git -C "${cell_source}" apply --reverse --check "${overlay_patch}" 2>/dev/null; then
    :
else
    printf 'WP-445 OpenAL Soft overlay is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi
if git -C "${cell_source}" apply --check "${voice_budget_patch}" 2>/dev/null; then
    git -C "${cell_source}" apply "${voice_budget_patch}"
elif git -C "${cell_source}" apply --reverse --check "${voice_budget_patch}" 2>/dev/null; then
    :
else
    printf 'WP-865 OpenAL Soft voice budget is neither cleanly applicable nor already applied\n' >&2
    exit 1
fi
grep -Fq 'option(ALSOFT_BACKEND_PS3' "${cell_source}/CMakeLists.txt"
grep -Fq 'Ps3BackendFactory::getFactory' "${cell_source}/alc/backends/ps3.cpp"
grep -Fq 'allocVoices(8)' "${cell_source}/alc/context.cpp"

openal_options=(
    -G Ninja
    -DCMAKE_BUILD_TYPE=Release
    -DLIBTYPE=STATIC
    -DALSOFT_UTILS=OFF
    -DALSOFT_EXAMPLES=OFF
    -DALSOFT_INSTALL=ON
    -DALSOFT_INSTALL_CONFIG=OFF
    -DALSOFT_INSTALL_HRTF_DATA=OFF
    -DALSOFT_INSTALL_AMBDEC_PRESETS=OFF
    -DALSOFT_INSTALL_EXAMPLES=OFF
    -DALSOFT_INSTALL_UTILS=OFF
    -DALSOFT_UPDATE_BUILD_VERSION=OFF
    -DALSOFT_DLOPEN=OFF
    -DALSOFT_RTKIT=OFF
    -DALSOFT_EAX=OFF
    -DALSOFT_EMBED_HRTF_DATA=OFF
    -DALSOFT_CPUEXT_SSE=OFF
    -DALSOFT_CPUEXT_SSE2=OFF
    -DALSOFT_CPUEXT_SSE3=OFF
    -DALSOFT_CPUEXT_SSE4_1=OFF
    -DALSOFT_CPUEXT_NEON=OFF
    -DALSOFT_BACKEND_ALSA=OFF
    -DALSOFT_BACKEND_COREAUDIO=OFF
    -DALSOFT_BACKEND_JACK=OFF
    -DALSOFT_BACKEND_OBOE=OFF
    -DALSOFT_BACKEND_OPENSL=OFF
    -DALSOFT_BACKEND_OSS=OFF
    -DALSOFT_BACKEND_PIPEWIRE=OFF
    -DALSOFT_BACKEND_PORTAUDIO=OFF
    -DALSOFT_BACKEND_PULSEAUDIO=OFF
    -DALSOFT_BACKEND_SDL2=OFF
    -DALSOFT_BACKEND_SNDIO=OFF
    -DALSOFT_BACKEND_SOLARIS=OFF
    -DALSOFT_BACKEND_WAVE=OFF
)

cmake -S "${upstream_source}" -B "${host_build}" \
    "${openal_options[@]}" \
    -DCMAKE_INSTALL_PREFIX="${host_prefix}"
cmake --build "${host_build}" --parallel "${jobs}"
cmake --install "${host_build}"

pthread_prefix="${OPENMW_PS3_OPENAL_PTHREAD_PREFIX:-${cache_home}/openmw-ps3/wp395-final/pthread-prefix}"
gthread_library="${OPENMW_PS3_OPENAL_GTHREAD_LIBRARY:-${cache_home}/openmw-ps3/wp395-final/supplement/libopenmw_ps3_gthread.a}"
[[ -s "${pthread_prefix}/lib/libpthread.a" ]]
[[ -s "${gthread_library}" ]]

ppu_common_flags="-mcpu=cell -mhard-float -fmodulo-sched -ffunction-sections -fdata-sections"
ppu_common_flags+=" -I${PS3DEV}/ppu/include -I${pthread_prefix}/include"
ppu_common_flags+=" -DINCLUDE_NP=1 -D_GNU_SOURCE=1 -D_POSIX_C_SOURCE=200809L"
ppu_common_flags+=" -include sys/types.h"
ppu_cxx_flags="${ppu_common_flags} -mminimal-toc"
ppu_cxx_flags+=" -D_GLIBCXX11_USE_C99_STDIO -D_GLIBCXX_USE_C99_STDIO=1"
ppu_cxx_flags+=" -D_GLIBCXX_USE_C99_STDLIB=1 -D__PSL1GHT__=1"
ppu_cxx_flags+=" -D_GLIBCXX_HAS_GTHREADS=1 -D_GLIBCXX_USE_PTHREAD_RWLOCK_T=1"
ppu_cxx_flags+=" -D_GLIBCXX_USE_SCHED_YIELD=1 -I${root}/platform/ps3/toolchain"
ppu_cxx_flags+=" -include ${overlay_dir}/openal-soft-ps3-compat.hpp"

cmake -S "${cell_source}" -B "${ppu_build}" \
    "${openal_options[@]}" \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DCMAKE_INSTALL_PREFIX="${ppu_prefix}" \
    -DCMAKE_C_FLAGS="${ppu_common_flags}" \
    -DCMAKE_CXX_FLAGS="${ppu_cxx_flags}" \
    -DALSOFT_BACKEND_PS3=ON \
    -DALSOFT_REQUIRE_PS3=ON
cmake --build "${ppu_build}" --parallel "${jobs}"
cmake --install "${ppu_build}"

for prefix in "${host_prefix}" "${ppu_prefix}"; do
    [[ -s "${prefix}/include/AL/al.h" ]]
    [[ -s "${prefix}/include/AL/alc.h" ]]
    [[ -s "${prefix}/include/AL/alext.h" ]]
    [[ -s "${prefix}/include/AL/efx.h" ]]
    [[ -s "${prefix}/lib/libopenal.a" ]]
done
"${PS3DEV}/ppu/bin/ppu-nm" -C "${ppu_prefix}/lib/libopenal.a" | \
    grep -F 'Ps3BackendFactory::getFactory()' >/dev/null
"${PS3DEV}/ppu/bin/ppu-nm" -u "${ppu_prefix}/lib/libopenal.a" | \
    grep -F 'audioPortOpen' >/dev/null

common_host_args=(
    -DBUILD_TESTING=ON
    -DCMAKE_BUILD_TYPE=Release
    -DOPENMW_PS3_BUILD_OPENAL_PROBE=ON
    -DOPENMW_PS3_OPENAL_STARTUP_LEVEL=5
    "-DOPENMW_PS3_OPENAL_INCLUDE_DIR=${host_prefix}/include"
    "-DOPENMW_PS3_OPENAL_LIBRARY=${host_prefix}/lib/libopenal.a"
)
cmake -S "${root}" -B "${host_contract}" -G Ninja \
    "${common_host_args[@]}"
cmake --build "${host_contract}" --parallel "${jobs}"
ALSOFT_DRIVERS=null ctest --test-dir "${host_contract}" --output-on-failure
host_probe="${host_contract}/platform/ps3/deps/openmw_ps3_openal_probe"
host_result="$(ALSOFT_DRIVERS=null "${host_probe}")"
printf '%s\n' "${host_result}" | tee \
    "${host_contract}/openmw_ps3_openal_probe.txt"
grep -Fq 'openal_result passed=1 static=1 device=1 context=1 frequency=1 extensions=1 buffer=1 efx=1 queue=1 playback=1 hz=48000' \
    <<< "${host_result}"
grep -Fq "hash=${expected_semantic_hash}" <<< "${host_result}"
grep -Fq 'OPENMW_PS3_WP445_OPENAL_END failures=0' <<< "${host_result}"

cmake -S "${root}" -B "${sanitize_contract}" -G Ninja \
    "${common_host_args[@]}" \
    '-DCMAKE_C_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_CXX_FLAGS=-fsanitize=address,undefined -fno-omit-frame-pointer' \
    '-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address,undefined'
cmake --build "${sanitize_contract}" --parallel "${jobs}"
ALSOFT_DRIVERS=null ASAN_OPTIONS=detect_leaks=1 UBSAN_OPTIONS=print_stacktrace=1 \
    ctest --test-dir "${sanitize_contract}" --output-on-failure

for level in 0 1 2 3 4; do
    diagnostic_build="${diagnostic_root}-${level}"
    cmake -S "${root}" -B "${diagnostic_build}" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DOPENMW_PS3_BUILD_OPENAL_PROBE=ON \
        -DOPENMW_PS3_OPENAL_STARTUP_LEVEL="${level}" \
        -DOPENMW_PS3_OPENAL_INCLUDE_DIR="${host_prefix}/include" \
        -DOPENMW_PS3_OPENAL_LIBRARY="${host_prefix}/lib/libopenal.a"
    cmake --build "${diagnostic_build}" --target openmw_ps3_openal_probe \
        --parallel "${jobs}"
    diagnostic_probe="${diagnostic_build}/platform/ps3/deps/openmw_ps3_openal_probe"
    set +e
    diagnostic_result="$(ALSOFT_DRIVERS=null "${diagnostic_probe}" 2>&1)"
    diagnostic_status=$?
    set -e
    [[ "${diagnostic_status}" -ne 0 ]]
    grep -Fq 'openal_result passed=0' <<< "${diagnostic_result}"
    grep -Fq 'OPENMW_PS3_WP445_OPENAL_END failures=1' <<< "${diagnostic_result}"
done

PS3DEV="${PS3DEV}" bash \
    "${root}/scripts/make-ps3-libstdcxx-globals-object.sh" \
    "${compat_object}"
cmake -S "${root}" -B "${ppu_contract}" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="${root}/cmake/ps3/PS3Toolchain.cmake" \
    -DOPENMW_PS3_BUILD_OPENAL_PROBE=ON \
    -DOPENMW_PS3_OPENAL_STARTUP_LEVEL=5 \
    -DOPENMW_PS3_OPENAL_INCLUDE_DIR="${ppu_prefix}/include" \
    -DOPENMW_PS3_OPENAL_LIBRARY="${ppu_prefix}/lib/libopenal.a" \
    -DOPENMW_PS3_LIBSTDCXX_GLOBALS_OBJECT="${compat_object}" \
    -DOPENMW_PS3_GTHREAD_INCLUDE_DIR="${root}/platform/ps3/toolchain" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_INCLUDE_DIR="${pthread_prefix}/include" \
    -DOPENMW_PS3_GTHREAD_SUPPLEMENT_LIBRARY="${gthread_library}" \
    -DOPENMW_PS3_GTHREAD_PTHREAD_LIBRARY="${pthread_prefix}/lib/libpthread.a"
cmake --build "${ppu_contract}" --target openmw_ps3_openal_probe \
    --parallel "${jobs}"

ppu_probe="${ppu_contract}/platform/ps3/deps/openmw_ps3_openal_probe.elf"
size_file="${ppu_contract}/openmw_ps3_openal_probe.size.txt"
"${PS3DEV}/ppu/bin/ppu-size" "${ppu_probe}" | tee "${size_file}"
ppu_bss="$(awk 'NR == 2 { print $3 }' "${size_file}")"
ppu_total="$(awk 'NR == 2 { print $4 }' "${size_file}")"
[[ "${ppu_bss}" =~ ^[0-9]+$ && "${ppu_bss}" -lt 1048576 ]]
[[ "${ppu_total}" =~ ^[0-9]+$ && "${ppu_total}" -lt 4194304 ]]

OPENMW_PS3_OPENAL_BUILD_DIR="${ppu_contract}" \
OPENMW_PS3_OPENAL_STAGE_DIR="${root}/build/wp445-openal-rpcs3" \
    bash "${root}/scripts/package-openal-probe.sh"

sha256sum \
    "${archive}" \
    "${upstream_source}/COPYING" \
    "${overlay_patch}" \
    "${voice_budget_patch}" \
    "${compat_object}" \
    "${host_prefix}/lib/libopenal.a" \
    "${ppu_prefix}/lib/libopenal.a" \
    "${host_probe}" \
    "${ppu_probe}" | tee "${work_root}/wp445-sha256.txt"

printf '%s\n' \
    'WP-445 OpenAL Soft runtime contract passed:' \
    '  version: 1.23.1' \
    '  Cell backend: native PSL1GHT PS3 System Audio' \
    '  format: 48 kHz, stereo float, 256-frame hardware blocks' \
    '  compiled features: static OpenAL 1.1, EFX, HRTF and SOFT extensions' \
    '  host backend: null (deterministic contract only)' \
    "  semantic hash: ${expected_semantic_hash}" \
    "  PPU BSS: ${ppu_bss} bytes" \
    "  PPU total: ${ppu_total} bytes" \
    "  Cell prefix: ${ppu_prefix}" \
    "  RPCS3-ready stage: ${root}/build/wp445-openal-rpcs3"
