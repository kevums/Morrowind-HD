#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
build_dir="${OPENMW_PS3_ICU_BUILD_DIR:-${root}/build/wp405-contract-ppu}"
stage_dir="${OPENMW_PS3_ICU_STAGE_DIR:-${root}/build/wp405-contract-rpcs3}"
data_archive="${OPENMW_PS3_ICU_DATA_ARCHIVE:-${root}/build/wp405-icu-ppu/data/out/icudt70b.dat}"
elf="${build_dir}/platform/ps3/deps/openmw_ps3_icu_probe.elf"
linked_elf="${stage_dir}/openmw_ps3_icu_probe.elf"
eboot="${stage_dir}/USRDIR/EBOOT.BIN"
staged_data="${stage_dir}/USRDIR/icudt70b.dat"
content_id="UP0001-OMWP00001_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

stage_dir="$(realpath -m "${stage_dir}")"
case "${stage_dir}" in
  "${root}"/build/*) ;;
  *) printf 'ICU stage must stay below %s/build: %s\n' "${root}" "${stage_dir}" >&2; exit 1 ;;
esac
[[ -f "${elf}" ]] || { printf 'Missing ELF: %s\n' "${elf}" >&2; exit 1; }
[[ -f "${data_archive}" ]] || { printf 'Missing ICU data: %s\n' "${data_archive}" >&2; exit 1; }

mkdir -p "${stage_dir}/USRDIR"
cp "${elf}" "${linked_elf}"
cp "${data_archive}" "${staged_data}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${elf}" "${linked_elf}" "${eboot}" "${staged_data}"
printf 'RPCS3-ready WP-405 EBOOT: %s\n' "${eboot}"
printf 'RPCS3-ready WP-405 ICU data: %s\n' "${staged_data}"
