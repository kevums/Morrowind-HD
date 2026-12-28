#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

tested_stage="${OPENMW_PS3_TESTED_STAGE:-${root}/artifacts/updates/wp760-v1.21-early-pthread-init-rpcs3/stage}"
tested_stage="$(realpath "${tested_stage}")"
tested_manifest="$(dirname "${tested_stage}")/PAYLOAD-SHA256SUMS"
label="wp765-v1.21-early-pthread-init-hardware"
output_dir="${OPENMW_PS3_WP765_OUTPUT_DIR:-${root}/artifacts/updates/${label}}"
output_dir="$(realpath -m "${output_dir}")"
stage_dir="${output_dir}/stage"
param_template="${root}/config/param-openmw-wp765-hardware.xml"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_eboot_sha256="2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c"
raw_pkg="${output_dir}/openmw-ps3-${label}-update.pkg"
final_pkg="${output_dir}/openmw-ps3-${label}-update.gnpdrm.pkg"
payload_manifest="${output_dir}/PAYLOAD-SHA256SUMS"
package_verification="${output_dir}/PACKAGE-VERIFICATION.json"
package_contents="${output_dir}/PACKAGE-CONTENTS.txt"

case "${tested_stage}" in
  "${root}"/artifacts/updates/*/stage) ;;
  *) printf 'Tested stage must be an update stage below %s/artifacts/updates: %s\n' \
       "${root}" "${tested_stage}" >&2; exit 1 ;;
esac
case "${output_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'WP-765 output must stay below %s/artifacts/updates: %s\n' \
       "${root}" "${output_dir}" >&2; exit 1 ;;
esac
[[ "${tested_stage}" != "${stage_dir}" ]] || {
    printf 'Tested and output stages must be different\n' >&2
    exit 1
}

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json" \
    --host-tools "${PS3_HOST_TOOLS}"

for required in \
        PARAM.SFO USRDIR/EBOOT.BIN USRDIR/openmw/defaults.bin \
        USRDIR/openmw/openmw.cfg USRDIR/openmw/resources/version; do
    [[ -s "${tested_stage}/${required}" ]] || {
        printf 'RPCS3-tested stage is incomplete: %s\n' \
            "${tested_stage}/${required}" >&2
        exit 1
    }
done
[[ -s "${param_template}" ]]
[[ -s "${tested_manifest}" ]]
actual_eboot_sha256="$(sha256sum "${tested_stage}/USRDIR/EBOOT.BIN" \
    | awk '{print $1}')"
[[ "${actual_eboot_sha256}" == "${expected_eboot_sha256}" ]] || {
    printf 'WP-765 requires the exact RPCS3-passed EBOOT: expected=%s actual=%s\n' \
        "${expected_eboot_sha256}" "${actual_eboot_sha256}" >&2
    exit 1
}
[[ "$(wc -l < "${tested_manifest}")" -eq 353 ]]
(cd "${tested_stage}" && sha256sum --check --strict "${tested_manifest}" \
    >/dev/null)
if find "${tested_stage}" -type l -print -quit | grep -q .; then
    printf 'RPCS3-tested stage must not contain symlinks\n' >&2
    exit 1
fi
blocked_payload="$(find "${tested_stage}" -type f \( \
    -iname '*.esm' -o -iname '*.esp' -o -iname '*.omwaddon' \
    -o -iname '*.omwgame' -o -iname '*.bsa' -o -iname '*.ba2' \
    -o -iname '*.bik' -o -iname '*.avi' -o -iname '*.mp4' \
    -o -iname '*.mpeg' -o -iname '*.mpg' -o -iname '*.webm' \
    -o -iname '*.wmv' -o -iname '*.rar' -o -iname '*.7z' \
    -o -iname '*.zip' \) -print -quit)"
[[ -z "${blocked_payload}" ]] || {
    printf 'RPCS3-tested stage contains prohibited game/mod content: %s\n' \
        "${blocked_payload}" >&2
    exit 1
}

mkdir -p "${output_dir}"
rm -rf "${stage_dir}" "${output_dir}/work"
rm -f "${raw_pkg}" "${final_pkg}" "${payload_manifest}" \
    "${package_verification}" "${package_contents}" \
    "${output_dir}/SHA256SUMS"
mkdir -p "${stage_dir}"
while IFS= read -r manifest_line; do
    relative_path="${manifest_line#*  }"
    relative_path="${relative_path#./}"
    case "${relative_path}" in
      ''|/*|..|../*|*/..|*/../*)
        printf 'Unsafe tested-manifest path: %s\n' "${relative_path}" >&2
        exit 1 ;;
    esac
    mkdir -p "${stage_dir}/$(dirname "${relative_path}")"
    cp "${tested_stage}/${relative_path}" \
        "${stage_dir}/${relative_path}"
done < "${tested_manifest}"
python3 "${PS3_HOST_TOOLS}/sfo.py" \
    --title 'OpenMW PS3 WP765 HW Check' --appid OMWP00010 \
    -f "${param_template}" "${stage_dir}/PARAM.SFO"

[[ "$(sha256sum "${stage_dir}/USRDIR/EBOOT.BIN" | awk '{print $1}')" \
    == "${expected_eboot_sha256}" ]]
[[ "$(find "${stage_dir}" -type f | wc -l)" -eq 353 ]]
(cd "${stage_dir}" && find . -type f -print0 | LC_ALL=C sort -z \
    | xargs -0 sha256sum) > "${payload_manifest}"

python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" \
    "${stage_dir}/" "${raw_pkg}"
python3 "${root}/tools/verify_ps3_raw_pkg.py" \
    --host-tools "${PS3_HOST_TOOLS}" \
    --package "${raw_pkg}" \
    --expected-content-id "${content_id}" \
    --expected-items 412 \
    --expected-files 353 \
    --expected-directories 59 \
    --expected-path /PARAM.SFO \
    --expected-path /USRDIR/EBOOT.BIN \
    --expected-path /USRDIR/openmw/defaults.bin \
    --expected-path /USRDIR/openmw/openmw.cfg \
    --expected-path /USRDIR/openmw/resources/version \
    --forbid-path /USRDIR/openmw/Morrowind.esm \
    --forbid-path /USRDIR/openmw/Tribunal.esm \
    --forbid-path /USRDIR/openmw/Bloodmoon.esm \
    --expected-file-prefix-sha256 \
        "/USRDIR/EBOOT.BIN=18562048:${expected_eboot_sha256}" \
    --output "${package_verification}" \
    --contents-output "${package_contents}"
if grep -Eiq '\.(esm|esp|omwaddon|omwgame|bsa|ba2|bik|avi|mp4|mpeg|mpg|webm|wmv|rar|7z|zip)$' \
        "${package_contents}"; then
    printf 'WP-765 package inventory contains prohibited game/mod content\n' >&2
    exit 1
fi

cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"
sha256sum "${param_template}" \
    "${root}/scripts/package-hardware-validation-wp765.sh" \
    "${root}/tools/verify_ps3_raw_pkg.py" \
    "${PS3_HOST_TOOLS}/pkg.py" \
    "${stage_dir}/PARAM.SFO" "${stage_dir}/USRDIR/EBOOT.BIN" \
    "${stage_dir}/USRDIR/openmw/defaults.bin" \
    "${stage_dir}/USRDIR/openmw/openmw.cfg" \
    "${payload_manifest}" "${package_verification}" \
    "${package_contents}" "${raw_pkg}" "${final_pkg}" \
    > "${output_dir}/SHA256SUMS"

package_bytes="$(stat -c %s "${final_pkg}")"
package_sha256="$(sha256sum "${final_pkg}" | awk '{print $1}')"
printf 'OPENMW_PS3_WP765_HARDWARE package=%s bytes=%s sha256=%s eboot_sha256=%s files=353 verified=1\n' \
    "${final_pkg}" "${package_bytes}" "${package_sha256}" \
    "${expected_eboot_sha256}"
