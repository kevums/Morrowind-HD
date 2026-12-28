#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the linked Cell OpenMW executable}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
update_label="${OPENMW_PS3_UPDATE_LABEL:-wp470-v0.57-openmw-game-shell}"
update_dir="${OPENMW_PS3_UPDATE_DIR:-${root}/artifacts/updates/${update_label}}"
update_dir="$(realpath -m "${update_dir}")"
work_dir="${update_dir}/work"
stage_dir="${update_dir}/stage"
linked_elf="${work_dir}/openmw-game-shell.elf"
eboot="${stage_dir}/USRDIR/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json" \
    --host-tools "${PS3_HOST_TOOLS}"

case "${update_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'WP-470 update must stay below %s/artifacts/updates: %s\n' \
       "${root}" "${update_dir}" >&2; exit 1 ;;
esac
[[ -s "${source_elf}" ]] || {
    printf 'Missing linked OpenMW game-shell ELF: %s\n' "${source_elf}" >&2
    exit 1
}
"${PS3DEV}/ppu/bin/ppu-readelf" -h "${source_elf}" \
    | grep -Fq 'Machine:                           PowerPC64'
"${PS3DEV}/ppu/bin/ppu-nm" -C "${source_elf}" \
    | grep -F ' T OpenMWPS3::GameShell::begin()' >/dev/null

rm -rf "${work_dir}" "${stage_dir}"
mkdir -p "${work_dir}" "${stage_dir}/USRDIR"
cp "${source_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" \
    "${linked_elf}" "${eboot}" "${content_id}"
python3 "${PS3_HOST_TOOLS}/sfo.py" \
    --title "OpenMW PS3 Game Shell" --appid OMWP00010 \
    -f "${root}/config/param-openmw-game-shell.xml" \
    "${stage_dir}/PARAM.SFO"

payload="$(find "${stage_dir}" -type f -printf '%P\n' | LC_ALL=C sort)"
expected=$'PARAM.SFO\nUSRDIR/EBOOT.BIN'
[[ "${payload}" == "${expected}" ]] || {
    printf 'WP-470 payload is not exactly PARAM.SFO plus USRDIR/EBOOT.BIN:\n%s\n' \
        "${payload}" >&2
    exit 1
}

raw_pkg="${update_dir}/openmw-ps3-${update_label}-update.pkg"
final_pkg="${update_dir}/openmw-ps3-${update_label}-update.gnpdrm.pkg"
python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" \
    "${stage_dir}/" "${raw_pkg}"
cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"

sha256sum "${source_elf}" "${linked_elf}" \
    "${stage_dir}/PARAM.SFO" "${eboot}" "${raw_pkg}" "${final_pkg}" \
    > "${update_dir}/SHA256SUMS"
printf 'WP-470 two-file rolling game-shell update: %s\n' "${final_pkg}"
