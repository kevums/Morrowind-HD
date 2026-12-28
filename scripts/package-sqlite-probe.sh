#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
build_dir="${OPENMW_PS3_SQLITE_BUILD_DIR:-${root}/build/wp455-sqlite-ppu}"
stage_dir="${OPENMW_PS3_SQLITE_STAGE_DIR:-${root}/build/wp455-sqlite-rpcs3}"
elf="${build_dir}/platform/ps3/deps/openmw_ps3_sqlite_probe.elf"
linked_elf="${stage_dir}/openmw_ps3_sqlite_probe.elf"
usrdir="${stage_dir}/USRDIR"
eboot="${usrdir}/EBOOT.BIN"
content_id="UP0001-OMWP00006_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"

stage_dir="$(realpath -m "${stage_dir}")"
case "${stage_dir}" in
  "${root}"/build/*) ;;
  *) printf 'SQLite3 stage must stay below %s/build: %s\n' \
       "${root}" "${stage_dir}" >&2; exit 1 ;;
esac
[[ -f "${elf}" ]] || { printf 'Missing WP-455 ELF: %s\n' "${elf}" >&2; exit 1; }

mkdir -p "${usrdir}"
cp "${elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${elf}" "${linked_elf}" "${eboot}"
printf 'RPCS3-ready WP-455 EBOOT: %s\n' "${eboot}"
