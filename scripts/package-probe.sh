#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${OPENMW_PS3_BUILD_DIR:-${root}/build/wp010-probe}"
artifact_dir="${OPENMW_PS3_ARTIFACT_DIR:-${root}/artifacts/baseline/wp010-v0.1}"
artifact_dir="$(realpath -m "${artifact_dir}")"
update_dir="${OPENMW_PS3_UPDATE_DIR:-${root}/artifacts/updates/wp010-v0.1}"
update_dir="$(realpath -m "${update_dir}")"
elf="${build_dir}/platform/ps3/probe/openmw_ps3_cxx20_probe.elf"
content_id="UP0001-OMWP00001_00-0000000000000000"

: "${PS3DEV:?PS3DEV must point at the pinned PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned Python 3.12 packaging tools}"
python3 "${root}/tools/verify_toolchain.py" \
  --root "${PS3DEV}" \
  --lock "${root}/config/toolchain-lock.json" \
  --host-tools "${PS3_HOST_TOOLS}"

pkg_command=(python3 "${PS3_HOST_TOOLS}/pkg.py")
sfo_command=(python3 "${PS3_HOST_TOOLS}/sfo.py")
case "${artifact_dir}" in
  "${root}"/artifacts/*) ;;
  *) printf 'Artifact directory must stay below %s/artifacts: %s\n' "${root}" "${artifact_dir}" >&2; exit 1 ;;
esac
case "${update_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'Update directory must stay below %s/artifacts/updates: %s\n' "${root}" "${update_dir}" >&2; exit 1 ;;
esac
[[ -f "${elf}" ]] || { printf 'Missing ELF: %s\n' "${elf}" >&2; exit 1; }

rm -rf "${artifact_dir}/stage" "${update_dir}/stage"
mkdir -p "${artifact_dir}/stage/USRDIR" "${artifact_dir}/work" \
  "${update_dir}/stage/USRDIR"
cp "${elf}" "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf"
"${PS3DEV}/ppu/bin/ppu-strip" "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf"
"${PS3DEV}/bin/sprxlinker" "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf"

"${PS3DEV}/bin/make_self" \
  "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf" \
  "${artifact_dir}/openmw_ps3_cxx20_probe.self"
if [[ -x "${PS3DEV}/bin/fself" ]]; then
  "${PS3DEV}/bin/fself" \
    "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf" \
    "${artifact_dir}/openmw_ps3_cxx20_probe.fake.self"
fi

"${PS3DEV}/bin/make_self_npdrm" \
  "${artifact_dir}/work/openmw_ps3_cxx20_probe.elf" \
  "${artifact_dir}/stage/USRDIR/EBOOT.BIN" \
  "${content_id}"
"${sfo_command[@]}" --title "OpenMW PS3 C++20 Probe" --appid OMWP00001 \
  -f "${root}/config/param-probe.xml" "${artifact_dir}/stage/PARAM.SFO"
cp "${PS3DEV}/bin/ICON0.PNG" "${artifact_dir}/stage/ICON0.PNG"

raw_pkg="${artifact_dir}/openmw-ps3-wp010-v0.1.pkg"
final_pkg="${artifact_dir}/openmw-ps3-wp010-v0.1.gnpdrm.pkg"
"${pkg_command[@]}" --contentid "${content_id}" "${artifact_dir}/stage/" "${raw_pkg}"
cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"

cp "${artifact_dir}/stage/PARAM.SFO" "${update_dir}/stage/PARAM.SFO"
cp "${artifact_dir}/stage/USRDIR/EBOOT.BIN" "${update_dir}/stage/USRDIR/EBOOT.BIN"
update_raw_pkg="${update_dir}/openmw-ps3-wp010-v0.1-update.pkg"
update_final_pkg="${update_dir}/openmw-ps3-wp010-v0.1-update.gnpdrm.pkg"
"${pkg_command[@]}" --contentid "${content_id}" "${update_dir}/stage/" "${update_raw_pkg}"
cp "${update_raw_pkg}" "${update_final_pkg}"
"${PS3DEV}/bin/package_finalize" "${update_final_pkg}"

sha256sum "${elf}" "${artifact_dir}/stage/USRDIR/EBOOT.BIN" \
  "${artifact_dir}/openmw_ps3_cxx20_probe.self" "${raw_pkg}" "${final_pkg}" \
  > "${artifact_dir}/SHA256SUMS"
sha256sum "${update_dir}/stage/PARAM.SFO" "${update_dir}/stage/USRDIR/EBOOT.BIN" \
  "${update_raw_pkg}" "${update_final_pkg}" > "${update_dir}/SHA256SUMS"
printf 'Probe baseline package: %s\n' "${final_pkg}"
printf 'Probe two-file rolling update: %s\n' "${update_final_pkg}"
