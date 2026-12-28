#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_PREGAME_BUILD_DIR:-${root}/build/wp350-pregame-ppu}"
update_label="${OPENMW_PS3_UPDATE_LABEL:-wp350-v0.55-pregame-shell}"
update_dir="${OPENMW_PS3_UPDATE_DIR:-${root}/artifacts/updates/${update_label}}"
update_dir="$(realpath -m "${update_dir}")"
elf="${build_dir}/platform/ps3/frontend/openmw_ps3_pregame_probe.elf"
content_id="UP0001-OMWP00001_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned Python 3.12 packaging tools}"
python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json" \
    --host-tools "${PS3_HOST_TOOLS}"

case "${update_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'Update directory must stay below %s/artifacts/updates: %s\n' "${root}" "${update_dir}" >&2; exit 1 ;;
esac
[[ -f "${elf}" ]] || { printf 'Missing ELF: %s\n' "${elf}" >&2; exit 1; }

rm -rf "${update_dir}/stage" "${update_dir}/work"
mkdir -p "${update_dir}/stage/USRDIR" "${update_dir}/work"
cp "${elf}" "${update_dir}/work/openmw_ps3_pregame_probe.elf"
"${PS3DEV}/ppu/bin/ppu-strip" "${update_dir}/work/openmw_ps3_pregame_probe.elf"
"${PS3DEV}/bin/sprxlinker" "${update_dir}/work/openmw_ps3_pregame_probe.elf"
"${PS3DEV}/bin/make_self_npdrm" \
    "${update_dir}/work/openmw_ps3_pregame_probe.elf" \
    "${update_dir}/stage/USRDIR/EBOOT.BIN" \
    "${content_id}"
python3 "${PS3_HOST_TOOLS}/sfo.py" --title "OpenMW PS3 Pre-Game Shell" \
    --appid OMWP00001 -f "${root}/config/param-pregame-probe.xml" \
    "${update_dir}/stage/PARAM.SFO"

payload="$(find "${update_dir}/stage" -type f -printf '%P\n' | LC_ALL=C sort)"
expected=$'PARAM.SFO\nUSRDIR/EBOOT.BIN'
[[ "${payload}" == "${expected}" ]] || {
    printf 'Rolling update payload is not exactly PARAM.SFO plus USRDIR/EBOOT.BIN:\n%s\n' "${payload}" >&2
    exit 1
}

raw_pkg="${update_dir}/openmw-ps3-${update_label}-update.pkg"
final_pkg="${update_dir}/openmw-ps3-${update_label}-update.gnpdrm.pkg"
python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" \
    "${update_dir}/stage/" "${raw_pkg}"
cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"

sha256sum "${elf}" "${update_dir}/stage/PARAM.SFO" \
    "${update_dir}/stage/USRDIR/EBOOT.BIN" "${raw_pkg}" "${final_pkg}" \
    > "${update_dir}/SHA256SUMS"
printf '%s two-file rolling update: %s\n' "${update_label}" "${final_pkg}"
