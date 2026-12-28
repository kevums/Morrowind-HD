#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
early_patch="${repo_root}/overlays/psl1ght-e965e3d8/wp535-early-runtime-init.patch"
heap_patch="${repo_root}/overlays/psl1ght-e965e3d8/wp600-64k-heap-pages.patch"

: "${PS3DEV:?set PS3DEV to the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_PSL1GHT_SOURCE:?set this to a PSL1GHT git checkout containing the pinned commit}"
: "${OPENMW_PS3_EARLY_RUNTIME_PREFIX:?set this to the verified WP-535 runtime prefix}"
: "${OPENMW_PS3_HEAP_RUNTIME_PREFIX:?set this to a new output prefix}"

expected_commit="e965e3d895e13f4d6118e14556e7791967060ce6"
expected_crt="0335bf2c502da7bba637276d9a38b6951bdf548beff0ab1d3fd84811af93e124"
expected_librt="03e6b0b49ccebbc23568926812856c9dc60baa3d6613cde1b07053ea15e476f2"
expected_libc="2633cc09da7dab23409e5471237743ebc9fa8ee1466346e1a7ff4c151fd17e13"

source_root="$(realpath "${OPENMW_PS3_PSL1GHT_SOURCE}")"
base_prefix="$(realpath "${OPENMW_PS3_EARLY_RUNTIME_PREFIX}")"
output_prefix="$(realpath -m "${OPENMW_PS3_HEAP_RUNTIME_PREFIX}")"
[[ "${output_prefix}" != "${base_prefix}" ]] || {
    echo "WP-600 heap prefix must not overwrite the verified WP-535 prefix" >&2
    exit 1
}
if [[ -e "${output_prefix}" ]] && find "${output_prefix}" -mindepth 1 -print -quit | grep -q .; then
    echo "WP-600 heap prefix must be new or empty: ${output_prefix}" >&2
    exit 1
fi

for required in "${early_patch}" "${heap_patch}" \
    "${base_prefix}/lv2-crt0.o" "${base_prefix}/librt.a" "${base_prefix}/libc.a"; do
    [[ -f "${required}" ]] || { echo "Missing WP-600 heap input: ${required}" >&2; exit 1; }
done
git -C "${source_root}" cat-file -e "${expected_commit}^{commit}"

actual_crt="$(sha256sum "${base_prefix}/lv2-crt0.o" | awk '{print $1}')"
actual_librt="$(sha256sum "${base_prefix}/librt.a" | awk '{print $1}')"
actual_libc="$(sha256sum "${base_prefix}/libc.a" | awk '{print $1}')"
[[ "${actual_crt}" == "${expected_crt}" \
    && "${actual_librt}" == "${expected_librt}" \
    && "${actual_libc}" == "${expected_libc}" ]] || {
    echo "WP-600 base prefix does not match the verified WP-535 runtime" >&2
    exit 1
}

work="$(mktemp -d "${TMPDIR:-/tmp}/openmw-ps3-wp600-heap.XXXXXX")"
trap 'rm -rf -- "${work}"' EXIT
pristine="${work}/pristine"
mkdir -p "${pristine}" "${output_prefix}"
git -C "${source_root}" archive "${expected_commit}" \
    ppu/crt/crt1.c ppu/librt/sbrk.c ppu/include | tar -x -C "${pristine}"
git -C "${pristine}" apply --check "${early_patch}"
git -C "${pristine}" apply "${early_patch}"
git -C "${pristine}" apply --check "${heap_patch}"
git -C "${pristine}" apply "${heap_patch}"

compiler="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-gcc"
archiver="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-ar"
ranlib="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-ranlib"
readelf="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-readelf"
for tool in "${compiler}" "${archiver}" "${ranlib}" "${readelf}"; do
    [[ -x "${tool}" ]] || { echo "Missing WP-600 heap tool: ${tool}" >&2; exit 1; }
done

"${compiler}" -O2 -mregnames -Wall -mcpu=cell -mhard-float -fmodulo-sched \
    -ffunction-sections -fdata-sections -DLIBRT_INTERNAL \
    -I"${pristine}/ppu/librt" -I"${pristine}/ppu/include" \
    -I"${pristine}/ppu/include/lv2" -I"${pristine}/ppu/include/sys" \
    -Wa,-mcell -c "${pristine}/ppu/librt/sbrk.c" -o "${work}/sbrk.o"

cp "${base_prefix}/lv2-crt0.o" "${base_prefix}/libc.a" \
    "${base_prefix}/librt.a" "${output_prefix}/"
"${archiver}" rD "${output_prefix}/librt.a" "${work}/sbrk.o"
"${ranlib}" -D "${output_prefix}/librt.a"

grep -Fq 'SYS_MEMORY_PAGE_SIZE_64K' "${pristine}/ppu/librt/sbrk.c"
grep -Fq $'#define MEM_PAGE_SIZE\t\t\t(64*1024)' "${pristine}/ppu/librt/sbrk.c"
"${readelf}" -SW "${work}/sbrk.o" | grep -q '\.ctors\.65455'
[[ "$("${archiver}" t "${output_prefix}/librt.a" | wc -l)" -eq 29 ]]
[[ "$(sha256sum "${output_prefix}/lv2-crt0.o" | awk '{print $1}')" == "${expected_crt}" ]]
[[ "$(sha256sum "${output_prefix}/libc.a" | awk '{print $1}')" == "${expected_libc}" ]]

heap_librt="$(sha256sum "${output_prefix}/librt.a" | awk '{print $1}')"
[[ "${heap_librt}" != "${expected_librt}" ]]
echo "WP600_HEAP_PAGE_BYTES 65536"
echo "WP600_HEAP_VIRTUAL_BYTES 268435456"
echo "WP600_HEAP_LIBRT sha256=${heap_librt}"
echo "WP600_HEAP_RUNTIME_PREFIX path=${output_prefix}"
