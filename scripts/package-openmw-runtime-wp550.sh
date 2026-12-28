#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OPENMW_ELF:?Set OPENMW_PS3_OPENMW_ELF to the linked Cell OpenMW executable}"
: "${OPENMW_PS3_OPENMW_BUILD_DIR:?Set OPENMW_PS3_OPENMW_BUILD_DIR to the configured OpenMW build directory}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

source_elf="$(realpath "${OPENMW_PS3_OPENMW_ELF}")"
build_dir="$(realpath "${OPENMW_PS3_OPENMW_BUILD_DIR}")"
update_label="${OPENMW_PS3_UPDATE_LABEL:-wp550-v0.82-single-toc-runtime}"
update_dir="${OPENMW_PS3_UPDATE_DIR:-${root}/artifacts/updates/${update_label}}"
update_dir="$(realpath -m "${update_dir}")"
work_dir="${update_dir}/work"
stage_dir="${update_dir}/stage"
runtime_dir="${stage_dir}/USRDIR/openmw"
linked_elf="${work_dir}/openmw-runtime.elf"
eboot="${stage_dir}/USRDIR/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
param_template="${OPENMW_PS3_PARAM_TEMPLATE:-${root}/config/param-openmw-game-shell.xml}"
package_title="${OPENMW_PS3_PACKAGE_TITLE:-OpenMW PS3 Runtime}"
param_template="$(realpath "${param_template}")"

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json" \
    --host-tools "${PS3_HOST_TOOLS}"

case "${update_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'WP-550 update must stay below %s/artifacts/updates: %s\n' \
       "${root}" "${update_dir}" >&2; exit 1 ;;
esac
case "${param_template}" in
  "${root}"/config/*) ;;
  *) printf 'PARAM.SFO template must stay below %s/config: %s\n' \
       "${root}" "${param_template}" >&2; exit 1 ;;
esac
[[ -s "${param_template}" ]] || {
    printf 'Missing PARAM.SFO template: %s\n' "${param_template}" >&2
    exit 1
}
[[ -n "${package_title}" ]] || {
    printf 'Package title must not be empty\n' >&2
    exit 1
}
[[ -s "${source_elf}" ]] || {
    printf 'Missing linked OpenMW runtime ELF: %s\n' "${source_elf}" >&2
    exit 1
}
for required in defaults.bin openmw.cfg; do
    [[ -s "${build_dir}/${required}" ]] || {
        printf 'Missing generated OpenMW runtime file: %s\n' \
            "${build_dir}/${required}" >&2
        exit 1
    }
done
[[ -d "${build_dir}/resources" ]] || {
    printf 'Missing generated OpenMW resource tree: %s\n' \
        "${build_dir}/resources" >&2
    exit 1
}
if find "${build_dir}/resources" -type l -print -quit | grep -q .; then
    printf 'OpenMW runtime resources must not contain symlinks\n' >&2
    exit 1
fi
grep -Fxq 'resources=./resources' "${build_dir}/openmw.cfg"
grep -Fxq 'data=./resources/vfs-mw' "${build_dir}/openmw.cfg"
runtime_file_count="$((2 + $(find "${build_dir}/resources" -type f | wc -l)))"
[[ "${runtime_file_count}" -ge 300 ]] || {
    printf 'OpenMW runtime inventory is unexpectedly small: %s files\n' \
        "${runtime_file_count}" >&2
    exit 1
}

"${PS3DEV}/ppu/bin/ppu-readelf" -h "${source_elf}" \
    | grep -Fq 'Machine:                           PowerPC64'
got_size_hex="$("${PS3DEV}/ppu/bin/ppu-readelf" -SW "${source_elf}" \
    | awk '$2 == ".got" { print $6 }')"
[[ "${got_size_hex}" =~ ^[[:xdigit:]]+$ ]] || {
    printf 'Unable to read the Cell ELF .got size: %s\n' "${source_elf}" >&2
    exit 1
}
(( 16#${got_size_hex} < 65536 )) || {
    printf 'Cell ELF exceeds the single-TOC .got limit: 0x%s\n' \
        "${got_size_hex}" >&2
    exit 1
}
"${PS3DEV}/ppu/bin/ppu-nm" -C "${source_elf}" \
    | grep -F ' T OpenMWPS3::GameShell::begin()' >/dev/null

rm -rf "${work_dir}" "${stage_dir}"
mkdir -p "${work_dir}" "${runtime_dir}"
cp "${source_elf}" "${linked_elf}"
cp "${build_dir}/defaults.bin" "${build_dir}/openmw.cfg" "${runtime_dir}/"
cp -a "${build_dir}/resources" "${runtime_dir}/resources"

blocked_payload="$(find "${runtime_dir}" -type f \( \
    -iname 'morrowind.esm' -o -iname 'morrowind.bsa' \
    -o -iname 'tribunal.esm' -o -iname 'tribunal.bsa' \
    -o -iname 'bloodmoon.esm' -o -iname 'bloodmoon.bsa' \
    -o -iname '*.esm' -o -iname '*.esp' -o -iname '*.omwaddon' \
    -o -iname '*.omwgame' -o -iname '*.bsa' -o -iname '*.ba2' \
    -o -iname '*.bik' -o -iname '*.avi' -o -iname '*.mp4' \
    -o -iname '*.mpeg' -o -iname '*.mpg' -o -iname '*.webm' \
    -o -iname '*.wmv' -o -iname '*.rar' -o -iname '*.7z' \
    -o -iname '*.zip' \) -print -quit)"
[[ -z "${blocked_payload}" ]] || {
    printf 'WP-550 runtime payload contains prohibited game/mod content: %s\n' \
        "${blocked_payload}" >&2
    exit 1
}
[[ "$(find "${runtime_dir}" -type f | wc -l)" -eq "${runtime_file_count}" ]]

"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" \
    "${linked_elf}" "${eboot}" "${content_id}"
python3 "${PS3_HOST_TOOLS}/sfo.py" \
    --title "${package_title}" --appid OMWP00010 \
    -f "${param_template}" \
    "${stage_dir}/PARAM.SFO"

payload_file_count="$(find "${stage_dir}" -type f | wc -l)"
[[ "${payload_file_count}" -eq "$((runtime_file_count + 2))" ]] || {
    printf 'WP-550 staged file count mismatch: expected=%s actual=%s\n' \
        "$((runtime_file_count + 2))" "${payload_file_count}" >&2
    exit 1
}
(cd "${stage_dir}" && find . -type f -print0 | LC_ALL=C sort -z \
    | xargs -0 sha256sum) > "${update_dir}/PAYLOAD-SHA256SUMS"

raw_pkg="${update_dir}/openmw-ps3-${update_label}-update.pkg"
final_pkg="${update_dir}/openmw-ps3-${update_label}-update.gnpdrm.pkg"
python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" \
    "${stage_dir}/" "${raw_pkg}"
cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"

sha256sum "${source_elf}" "${linked_elf}" \
    "${stage_dir}/PARAM.SFO" "${eboot}" \
    "${stage_dir}/USRDIR/openmw/defaults.bin" \
    "${stage_dir}/USRDIR/openmw/openmw.cfg" \
    "${update_dir}/PAYLOAD-SHA256SUMS" "${raw_pkg}" "${final_pkg}" \
    > "${update_dir}/SHA256SUMS"
printf 'WP-550 free runtime update: %s (runtime_files=%s payload_files=%s)\n' \
    "${final_pkg}" "${runtime_file_count}" "${payload_file_count}"
