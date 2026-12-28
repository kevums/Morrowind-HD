#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
psl1ght_patch_path="${repo_root}/overlays/psl1ght-e965e3d8/wp535-early-runtime-init.patch"
newlib_patch_path="${repo_root}/overlays/ps3toolchain-da9c7f75/wp535-early-newlib-lock-init.patch"

: "${PS3DEV:?set PS3DEV to the pinned GCC 13 PS3 toolchain root}"
: "${OPENMW_PS3_PSL1GHT_SOURCE:?set OPENMW_PS3_PSL1GHT_SOURCE to the pinned PSL1GHT checkout}"
: "${OPENMW_PS3_PS3TOOLCHAIN_SOURCE:?set OPENMW_PS3_PS3TOOLCHAIN_SOURCE to the pinned ps3toolchain checkout}"
: "${OPENMW_PS3_RUNTIME_PREFIX:?set OPENMW_PS3_RUNTIME_PREFIX to the generated runtime prefix}"

expected_psl1ght_commit="e965e3d895e13f4d6118e14556e7791967060ce6"
expected_ps3toolchain_commit="da9c7f75fad22e45b61fbdd286ae5de5d8ac28ce"
expected_installed_crt_sha256="47689bc332f14f91be956b1c75c0fd16b6fef7baefc6e754360e2619c059f523"
expected_installed_librt_sha256="31359e3ccede2ee3a708d06b93220b3df2f965f3289c739d5044b52a055b5f86"
expected_installed_libc_sha256="ce492949bbc15bcff810cd0cf6b2175c222cdf0a9fa00f9f4ba761a462047d46"
expected_installed_lock_sha256="20ca888f057aae9804b4398dff223652073e9509a31702e9b72b3e77ebd02829"
expected_early_crt_sha256="0335bf2c502da7bba637276d9a38b6951bdf548beff0ab1d3fd84811af93e124"
expected_early_librt_sha256="03e6b0b49ccebbc23568926812856c9dc60baa3d6613cde1b07053ea15e476f2"
expected_early_lock_sha256="b19128e9de995995275e73f4d376f6c363de7732d496e32c0801bbbff2ad67cd"
expected_early_libc_sha256="2633cc09da7dab23409e5471237743ebc9fa8ee1466346e1a7ff4c151fd17e13"
actual_psl1ght_commit="$(git -C "${OPENMW_PS3_PSL1GHT_SOURCE}" rev-parse HEAD)"
actual_ps3toolchain_commit="$(git -C "${OPENMW_PS3_PS3TOOLCHAIN_SOURCE}" rev-parse HEAD)"
if [[ "${actual_psl1ght_commit}" != "${expected_psl1ght_commit}" ]]; then
    echo "PSL1GHT commit mismatch: expected ${expected_psl1ght_commit}, got ${actual_psl1ght_commit}" >&2
    exit 1
fi
if [[ "${actual_ps3toolchain_commit}" != "${expected_ps3toolchain_commit}" ]]; then
    echo "ps3toolchain commit mismatch: expected ${expected_ps3toolchain_commit}, got ${actual_ps3toolchain_commit}" >&2
    exit 1
fi

compiler="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-gcc"
linker="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-ld"
archiver="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-ar"
ranlib="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-ranlib"
readelf="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-readelf"
objcopy="${PS3DEV}/ppu/bin/powerpc64-ps3-elf-objcopy"
installed_crt="${PS3DEV}/ppu/powerpc64-ps3-elf/lib/lv2-crt0.o"
installed_librt="${PS3DEV}/ppu/lib/librt.a"
installed_libc="$(readlink -f "$("${compiler}" -print-file-name=libc.a)")"
source_root="${OPENMW_PS3_PSL1GHT_SOURCE}/ppu"
include_root="${source_root}/include"
work="${OPENMW_PS3_RUNTIME_PREFIX}/work"
pristine="${work}/pristine"
toolchain_pristine="${work}/ps3toolchain-pristine"
installed_members="${work}/installed-librt"
installed_libc_members="${work}/installed-libc"

for required in "${compiler}" "${linker}" "${archiver}" "${ranlib}" \
    "${readelf}" "${objcopy}" "${installed_crt}" "${installed_librt}" \
    "${installed_libc}" "${psl1ght_patch_path}" "${newlib_patch_path}"; do
    if [[ ! -f "${required}" ]]; then
        echo "Required WP-535 input is missing: ${required}" >&2
        exit 1
    fi
done

installed_crt_sha256="$(sha256sum "${installed_crt}" | awk '{print $1}')"
installed_librt_sha256="$(sha256sum "${installed_librt}" | awk '{print $1}')"
installed_libc_sha256="$(sha256sum "${installed_libc}" | awk '{print $1}')"
if [[ "${installed_crt_sha256}" != "${expected_installed_crt_sha256}" ]]; then
    echo "Installed lv2-crt0.o hash mismatch: ${installed_crt_sha256}" >&2
    exit 1
fi
if [[ "${installed_librt_sha256}" != "${expected_installed_librt_sha256}" ]]; then
    echo "Installed librt.a hash mismatch: ${installed_librt_sha256}" >&2
    exit 1
fi
if [[ "${installed_libc_sha256}" != "${expected_installed_libc_sha256}" ]]; then
    echo "Installed libc.a hash mismatch: ${installed_libc_sha256}" >&2
    exit 1
fi

mkdir -p "${pristine}" "${toolchain_pristine}" "${installed_members}" \
    "${installed_libc_members}"
git -C "${OPENMW_PS3_PSL1GHT_SOURCE}" archive "${expected_psl1ght_commit}" \
    ppu/crt/crt0.S ppu/crt/crt1.c ppu/librt/sbrk.c \
    | tar -x -C "${pristine}"
git -C "${OPENMW_PS3_PS3TOOLCHAIN_SOURCE}" archive "${expected_ps3toolchain_commit}" \
    patches/newlib-1.20.0-PS3.patch \
    | tar -x -C "${toolchain_pristine}"
(
    cd "${installed_members}"
    "${archiver}" x "${installed_librt}" sbrk.o
)
(
    cd "${installed_libc_members}"
    "${archiver}" x "${installed_libc}" lib_a-lock_internal.o
)
installed_lock_sha256="$(sha256sum \
    "${installed_libc_members}/lib_a-lock_internal.o" | awk '{print $1}')"
if [[ "${installed_lock_sha256}" != "${expected_installed_lock_sha256}" ]]; then
    echo "Installed Newlib lock member hash mismatch: ${installed_lock_sha256}" >&2
    exit 1
fi

git -C "${toolchain_pristine}" apply --check --ignore-space-change \
    "${newlib_patch_path}"
git -C "${toolchain_pristine}" apply --ignore-space-change \
    "${newlib_patch_path}"
if ! grep -q 'constructor(82)' \
    "${toolchain_pristine}/patches/newlib-1.20.0-PS3.patch"; then
    echo "Patched Newlib source does not contain the priority-82 initializer" >&2
    exit 1
fi

crt_flags=(
    -O2
    -mcpu=cell
    -mregnames
    -Wall
    -mhard-float
    -fmodulo-sched
    -ffunction-sections
    -fdata-sections
    -I"${source_root}/crt"
    -I"${include_root}"
    -Wa,-mcell
)
librt_flags=(
    -O2
    -mregnames
    -Wall
    -mcpu=cell
    -mhard-float
    -fmodulo-sched
    -ffunction-sections
    -fdata-sections
    -DLIBRT_INTERNAL
    -I"${source_root}/librt"
    -I"${include_root}"
    -I"${include_root}/lv2"
    -I"${include_root}/sys"
    -Wa,-mcell
)

"${compiler}" "${crt_flags[@]}" -D__ASSEMBLY__ -c \
    "${pristine}/ppu/crt/crt0.S" -o "${work}/crt0.o"
"${compiler}" "${crt_flags[@]}" -c \
    "${pristine}/ppu/crt/crt1.c" -o "${work}/crt1-baseline.o"
"${linker}" -r "${work}/crt0.o" "${work}/crt1-baseline.o" \
    -o "${work}/lv2-crt0-baseline.o"
if ! cmp -s "${work}/lv2-crt0-baseline.o" "${installed_crt}"; then
    echo "Pristine CRT rebuild does not match the installed lv2-crt0.o" >&2
    exit 1
fi

"${compiler}" "${librt_flags[@]}" -c \
    "${pristine}/ppu/librt/sbrk.c" -o "${work}/sbrk-baseline.o"
if ! cmp -s "${work}/sbrk-baseline.o" "${installed_members}/sbrk.o"; then
    echo "Pristine sbrk rebuild does not match the installed librt member" >&2
    exit 1
fi

git -C "${pristine}" apply --check "${psl1ght_patch_path}"
git -C "${pristine}" apply "${psl1ght_patch_path}"
"${compiler}" "${crt_flags[@]}" -c \
    "${pristine}/ppu/crt/crt1.c" -o "${work}/crt1.o"
"${linker}" -r "${work}/crt0.o" "${work}/crt1.o" \
    -o "${OPENMW_PS3_RUNTIME_PREFIX}/lv2-crt0.o"
"${compiler}" "${librt_flags[@]}" -c \
    "${pristine}/ppu/librt/sbrk.c" -o "${work}/sbrk.o"

cp "${installed_librt}" "${OPENMW_PS3_RUNTIME_PREFIX}/librt.a"
"${archiver}" rD "${OPENMW_PS3_RUNTIME_PREFIX}/librt.a" "${work}/sbrk.o"
"${ranlib}" -D "${OPENMW_PS3_RUNTIME_PREFIX}/librt.a"

"${objcopy}" --rename-section .ctors.65430=.ctors.65453 \
    "${installed_libc_members}/lib_a-lock_internal.o" \
    "${work}/lib_a-lock_internal.o"
cp "${installed_libc}" "${OPENMW_PS3_RUNTIME_PREFIX}/libc.a"
"${archiver}" rD "${OPENMW_PS3_RUNTIME_PREFIX}/libc.a" \
    "${work}/lib_a-lock_internal.o"
"${ranlib}" -D "${OPENMW_PS3_RUNTIME_PREFIX}/libc.a"

if ! "${readelf}" -SW "${OPENMW_PS3_RUNTIME_PREFIX}/lv2-crt0.o" \
    | grep -q '\.ctors\.65454'; then
    echo "Patched lv2-crt0.o does not contain the priority-81 initializer" >&2
    exit 1
fi
if ! "${readelf}" -SW "${work}/sbrk.o" | grep -q '\.ctors\.65455'; then
    echo "Patched sbrk.o does not contain the priority-80 initializer" >&2
    exit 1
fi
if [[ "$("${archiver}" t "${OPENMW_PS3_RUNTIME_PREFIX}/librt.a" | wc -l)" -ne 29 ]]; then
    echo "Patched librt.a member count changed" >&2
    exit 1
fi
if ! "${readelf}" -SW "${work}/lib_a-lock_internal.o" \
    | grep -q '\.ctors\.65453'; then
    echo "Patched Newlib lock member does not contain the priority-82 initializer" >&2
    exit 1
fi
if [[ "$("${archiver}" t "${OPENMW_PS3_RUNTIME_PREFIX}/libc.a" | wc -l)" -ne 517 ]]; then
    echo "Patched libc.a member count changed" >&2
    exit 1
fi

early_crt_sha256="$(sha256sum "${OPENMW_PS3_RUNTIME_PREFIX}/lv2-crt0.o" | awk '{print $1}')"
early_librt_sha256="$(sha256sum "${OPENMW_PS3_RUNTIME_PREFIX}/librt.a" | awk '{print $1}')"
early_lock_sha256="$(sha256sum "${work}/lib_a-lock_internal.o" | awk '{print $1}')"
early_libc_sha256="$(sha256sum "${OPENMW_PS3_RUNTIME_PREFIX}/libc.a" | awk '{print $1}')"
if [[ "${early_crt_sha256}" != "${expected_early_crt_sha256}"
    || "${early_librt_sha256}" != "${expected_early_librt_sha256}"
    || "${early_lock_sha256}" != "${expected_early_lock_sha256}"
    || "${early_libc_sha256}" != "${expected_early_libc_sha256}" ]]; then
    echo "Patched WP-535 runtime hash mismatch" >&2
    exit 1
fi

echo "WP535_BASELINE_CRT sha256=${installed_crt_sha256}"
echo "WP535_BASELINE_LIBRT sha256=${installed_librt_sha256}"
echo "WP535_BASELINE_LIBC sha256=${installed_libc_sha256}"
echo "WP535_BASELINE_NEWLIB_LOCK sha256=${installed_lock_sha256}"
echo "WP535_EARLY_CRT sha256=${early_crt_sha256}"
echo "WP535_EARLY_LIBRT sha256=${early_librt_sha256}"
echo "WP535_EARLY_NEWLIB_LOCK sha256=${early_lock_sha256}"
echo "WP535_EARLY_LIBC sha256=${early_libc_sha256}"
echo "WP535_EARLY_RUNTIME_PREFIX path=${OPENMW_PS3_RUNTIME_PREFIX}"
