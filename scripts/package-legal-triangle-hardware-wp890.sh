#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

tested_stage="${OPENMW_PS3_TESTED_STAGE:-${root}/artifacts/diagnostics/wp890-legal-triangle-hardware-rpcs3/stage}"
tested_stage="$(realpath "${tested_stage}")"
tested_root="$(dirname "${tested_stage}")"
tested_manifest="${tested_root}/PAYLOAD-SHA256SUMS"
label="wp890-v1.70-hardware-visible-world"
output_dir="${OPENMW_PS3_WP890_OUTPUT_DIR:-${root}/artifacts/updates/${label}}"
output_dir="$(realpath -m "${output_dir}")"
stage_dir="${output_dir}/stage"
content_id="UP0001-OMWP00010_00-0000000000000000"
raw_pkg="${output_dir}/openmw-ps3-${label}-update.pkg"
final_pkg="${output_dir}/openmw-ps3-${label}-update.gnpdrm.pkg"
payload_manifest="${output_dir}/PAYLOAD-SHA256SUMS"
package_verification="${output_dir}/PACKAGE-VERIFICATION.json"
package_contents="${output_dir}/PACKAGE-CONTENTS.txt"

expected_manifest_sha256="e8ea22ded02c251218437766b3213eac2b422d1974b2bb3934986a11b841b2e3"
expected_sfo_sha256="821e4fa5dda77c6dd91bae77860a74e149fdfea069fefe36cf21e92335ef10b9"
expected_eboot_sha256="343dc3a9130081c5f8d391456c6fcadd2f329a8c7ce74a944b5e0dbe429979fd"
expected_config_sha256="30312f76ac3539c707baa46a71a8f720f621e1049793cee94fdbf25e852ce781"
expected_fixture_sha256="173cdb9868280773f9505f260ce27db8e43605caa1ac525cc72059c3536ec48c"
expected_skeleton_sha256="70e63273a67554e901106f93de2b1eaffdb920942ccc8f094be914ac85057883"
expected_triangle_sha256="417d0fcc6e8ff1a0ac2b290aa1850d181164a168baba12edf10e4ec0c0da373d"
expected_texture_sha256="39c4e60fad6ec9227d7e7ca0230753e21eb74e2aa01c6a4bc170ea4bf8834267"
expected_settings_sha256="200d21310d9f4be2127ff4b3f61f35bc4e68c4dde11908ce76c842346e437bd9"

case "${tested_stage}" in
  "${root}"/artifacts/diagnostics/*/stage) ;;
  *) printf 'Tested stage must stay below %s/artifacts/diagnostics: %s\n' \
       "${root}" "${tested_stage}" >&2; exit 1 ;;
esac
case "${output_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'WP-890 output must stay below %s/artifacts/updates: %s\n' \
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
        USRDIR/openmw/openmw.cfg USRDIR/openmw/resources/version \
        USRDIR/config/openmw/settings.cfg \
        USRDIR/smoke/OpenMWPS3Smoke.omwgame \
        USRDIR/smoke/meshes/base_anim.nif \
        USRDIR/smoke/meshes/base_anim.kf \
        USRDIR/smoke/meshes/xbase_anim.1st.nif \
        USRDIR/smoke/meshes/xbase_anim.1st.kf \
        USRDIR/smoke/meshes/openmw_ps3_triangle.nif \
        USRDIR/smoke/textures/openmw_ps3_triangle.dds; do
    [[ -s "${tested_stage}/${required}" ]] || {
        printf 'RPCS3-tested stage is incomplete: %s\n' "${tested_stage}/${required}" >&2
        exit 1
    }
done
[[ -s "${tested_manifest}" ]]
[[ "$(sha256sum "${tested_manifest}" | awk '{print $1}')" == "${expected_manifest_sha256}" ]]
[[ "$(wc -l < "${tested_manifest}")" -eq 361 ]]
(cd "${tested_stage}" && sha256sum --check --strict "${tested_manifest}" >/dev/null)
if find "${tested_stage}" -type l -print -quit | grep -q .; then
    printf 'RPCS3-tested stage must not contain symlinks\n' >&2
    exit 1
fi

require_exact() {
    local relative="$1"
    local bytes="$2"
    local expected_sha256="$3"
    local path="${tested_stage}/${relative}"
    local actual_bytes actual_sha256
    actual_bytes="$(stat -c %s "${path}")"
    actual_sha256="$(sha256sum "${path}" | awk '{print $1}')"
    [[ "${actual_bytes}" == "${bytes}" && "${actual_sha256}" == "${expected_sha256}" ]] || {
        printf 'Exact WP-890 payload mismatch: %s bytes=%s sha256=%s\n' \
            "${relative}" "${actual_bytes}" "${actual_sha256}" >&2
        exit 1
    }
    grep -Fxq "${expected_sha256}  ./${relative}" "${tested_manifest}"
}

require_exact PARAM.SFO 1040 "${expected_sfo_sha256}"
require_exact USRDIR/EBOOT.BIN 18586800 "${expected_eboot_sha256}"
require_exact USRDIR/openmw/openmw.cfg 29339 "${expected_config_sha256}"
require_exact USRDIR/config/openmw/settings.cfg 108 "${expected_settings_sha256}"
require_exact USRDIR/smoke/OpenMWPS3Smoke.omwgame 5355 "${expected_fixture_sha256}"
require_exact USRDIR/smoke/meshes/base_anim.nif 165 "${expected_skeleton_sha256}"
require_exact USRDIR/smoke/meshes/base_anim.kf 165 "${expected_skeleton_sha256}"
require_exact USRDIR/smoke/meshes/xbase_anim.1st.nif 165 "${expected_skeleton_sha256}"
require_exact USRDIR/smoke/meshes/xbase_anim.1st.kf 165 "${expected_skeleton_sha256}"
require_exact USRDIR/smoke/meshes/openmw_ps3_triangle.nif 582 "${expected_triangle_sha256}"
require_exact USRDIR/smoke/textures/openmw_ps3_triangle.dds 144 "${expected_texture_sha256}"
grep -Fxq 'tes3mp-host=192.168.7.5' "${tested_stage}/USRDIR/openmw/openmw.cfg"
grep -Fxq 'tes3mp-port=25565' "${tested_stage}/USRDIR/openmw/openmw.cfg"
grep -Fxq 'content=OpenMWPS3Smoke.omwgame' "${tested_stage}/USRDIR/openmw/openmw.cfg"

blocked_payload="$(cd "${tested_stage}" && find . -type f \( \
    -iname '*.esm' -o -iname '*.esp' -o -iname '*.omwaddon' \
    -o -iname '*.omwgame' -o -iname '*.bsa' -o -iname '*.ba2' \
    -o -iname '*.bik' -o -iname '*.avi' -o -iname '*.mp4' \
    -o -iname '*.mpeg' -o -iname '*.mpg' -o -iname '*.webm' \
    -o -iname '*.wmv' -o -iname '*.rar' -o -iname '*.7z' \
    -o -iname '*.zip' \) -print | LC_ALL=C sort)"
[[ "${blocked_payload}" == './USRDIR/smoke/OpenMWPS3Smoke.omwgame' ]] || {
    printf 'WP-890 permits only its exact generated OMWGAME; found:\n%s\n' "${blocked_payload}" >&2
    exit 1
}

mkdir -p "${output_dir}"
rm -rf "${stage_dir}" "${output_dir}/work"
rm -f "${raw_pkg}" "${final_pkg}" "${payload_manifest}" \
    "${package_verification}" "${package_contents}" "${output_dir}/SHA256SUMS"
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
    cp "${tested_stage}/${relative_path}" "${stage_dir}/${relative_path}"
done < "${tested_manifest}"

[[ "$(find "${stage_dir}" -type f | wc -l)" -eq 361 ]]
(cd "${stage_dir}" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) \
    > "${payload_manifest}"
cmp -s "${tested_manifest}" "${payload_manifest}"

python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" "${stage_dir}/" "${raw_pkg}"
python3 "${root}/tools/verify_ps3_raw_pkg.py" \
    --host-tools "${PS3_HOST_TOOLS}" \
    --package "${raw_pkg}" \
    --expected-content-id "${content_id}" \
    --expected-items 425 \
    --expected-files 361 \
    --expected-directories 64 \
    --expected-path /PARAM.SFO \
    --expected-path /USRDIR/EBOOT.BIN \
    --expected-path /USRDIR/openmw/openmw.cfg \
    --expected-path /USRDIR/config/openmw/settings.cfg \
    --expected-path /USRDIR/smoke/OpenMWPS3Smoke.omwgame \
    --expected-path /USRDIR/smoke/meshes/base_anim.nif \
    --expected-path /USRDIR/smoke/meshes/base_anim.kf \
    --expected-path /USRDIR/smoke/meshes/xbase_anim.1st.nif \
    --expected-path /USRDIR/smoke/meshes/xbase_anim.1st.kf \
    --expected-path /USRDIR/smoke/meshes/openmw_ps3_triangle.nif \
    --expected-path /USRDIR/smoke/textures/openmw_ps3_triangle.dds \
    --forbid-path /USRDIR/openmw/Morrowind.esm \
    --forbid-path /USRDIR/openmw/Tribunal.esm \
    --forbid-path /USRDIR/openmw/Bloodmoon.esm \
    --expected-file-prefix-sha256 "/USRDIR/EBOOT.BIN=18586800:${expected_eboot_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/openmw/openmw.cfg=29339:${expected_config_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/config/openmw/settings.cfg=108:${expected_settings_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/OpenMWPS3Smoke.omwgame=5355:${expected_fixture_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/meshes/base_anim.nif=165:${expected_skeleton_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/meshes/base_anim.kf=165:${expected_skeleton_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/meshes/xbase_anim.1st.nif=165:${expected_skeleton_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/meshes/xbase_anim.1st.kf=165:${expected_skeleton_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/meshes/openmw_ps3_triangle.nif=582:${expected_triangle_sha256}" \
    --expected-file-prefix-sha256 "/USRDIR/smoke/textures/openmw_ps3_triangle.dds=144:${expected_texture_sha256}" \
    --output "${package_verification}" \
    --contents-output "${package_contents}"

blocked_inventory="$(awk -F '\t' \
    'tolower($3) ~ /\.(esm|esp|omwaddon|omwgame|bsa|ba2|bik|avi|mp4|mpeg|mpg|webm|wmv|rar|7z|zip)$/ { print $3 }' \
    "${package_contents}")"
[[ "${blocked_inventory}" == '/USRDIR/smoke/OpenMWPS3Smoke.omwgame' ]]

cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"
sha256sum \
    "${root}/config/param-openmw-wp890-hardware.xml" \
    "${root}/scripts/package-legal-triangle-hardware-wp890.sh" \
    "${root}/tools/verify_ps3_raw_pkg.py" \
    "${PS3_HOST_TOOLS}/pkg.py" \
    "${stage_dir}/PARAM.SFO" "${stage_dir}/USRDIR/EBOOT.BIN" \
    "${stage_dir}/USRDIR/openmw/openmw.cfg" \
    "${stage_dir}/USRDIR/config/openmw/settings.cfg" \
    "${stage_dir}/USRDIR/smoke/OpenMWPS3Smoke.omwgame" \
    "${stage_dir}/USRDIR/smoke/meshes/openmw_ps3_triangle.nif" \
    "${stage_dir}/USRDIR/smoke/textures/openmw_ps3_triangle.dds" \
    "${payload_manifest}" "${package_verification}" "${package_contents}" \
    "${raw_pkg}" "${final_pkg}" > "${output_dir}/SHA256SUMS"

package_bytes="$(stat -c %s "${final_pkg}")"
package_sha256="$(sha256sum "${final_pkg}" | awk '{print $1}')"
printf 'OPENMW_PS3_WP890_HARDWARE package=%s bytes=%s sha256=%s eboot_sha256=%s files=361 verified=1 generated_content=1\n' \
    "${final_pkg}" "${package_bytes}" "${package_sha256}" "${expected_eboot_sha256}"
