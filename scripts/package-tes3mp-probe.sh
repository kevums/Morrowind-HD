#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
work_package="${OPENMW_PS3_TES3MP_WORK_PACKAGE:-wp685}"
build_dir="${OPENMW_PS3_TES3MP_BUILD_DIR:-${root}/build/${work_package}-tes3mp-ppu}"
stage_dir="${OPENMW_PS3_TES3MP_STAGE_DIR:-${root}/build/${work_package}-tes3mp-rpcs3}"
elf="${build_dir}/platform/ps3/multiplayer/openmw_ps3_tes3mp_probe.elf"
linked_elf="${stage_dir}/openmw_ps3_tes3mp_probe.elf"
usrdir="${stage_dir}/USRDIR"
eboot="${usrdir}/EBOOT.BIN"
content_id="UP0001-OMWP00007_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

stage_dir="$(realpath -m "${stage_dir}")"
case "${stage_dir}" in
  "${root}"/build/*) ;;
  *) printf 'TES3MP stage must stay below %s/build: %s\n' \
       "${root}" "${stage_dir}" >&2; exit 1 ;;
esac
[[ -f "${elf}" ]] || { printf 'Missing %s ELF: %s\n' "${work_package}" "${elf}" >&2; exit 1; }

mkdir -p "${usrdir}"
cp "${elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${elf}" "${linked_elf}" "${eboot}"
printf 'RPCS3-ready %s EBOOT: %s\n' "${work_package}" "${eboot}"
