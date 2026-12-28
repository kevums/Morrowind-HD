#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

mode="${1:-}"
case "${mode}" in
  single-player)
    work_package="wp934"
    label="wp934-v1.72-single-player-cabin"
    tested_root="${root}/artifacts/diagnostics/wp934-single-player-cabin-hardware-rpcs3"
    expected_manifest_sha256="f3bddb44b9f690a0c0991e55e854e87016980260da50ab2d2de7c9c7f247c497"
    expected_sfo_sha256="259e7097abb1a16cf2e33f82fc31b1326424c0b52a8efc61cbea32d768b8b481"
    expected_files=372
    expected_directories=63
    expected_items=435
    required_session_sentinel="/USRDIR/openmw/wp894-single-player.enabled"
    ;;
  tes3mp)
    work_package="wp935"
    label="wp935-v1.73-tes3mp-cabin"
    tested_root="${root}/artifacts/diagnostics/wp935-tes3mp-cabin-hardware-rpcs3"
    expected_manifest_sha256="e2b4f6c8885753b9e1f05b6d14d00582d9283ff5612c73f9641678d1dd2df8cf"
    expected_sfo_sha256="b94897a9bd8baa896794ff56882c3baac5faab8ef2ab533d63c7e3e7e952a883"
    expected_files=371
    expected_directories=63
    expected_items=434
    required_session_sentinel=""
    ;;
  *) printf 'Usage: %s single-player|tes3mp\n' "$0" >&2; exit 2 ;;
esac

tested_stage="${tested_root}/stage"
tested_manifest="${tested_root}/PAYLOAD-SHA256SUMS"
output_dir="${root}/artifacts/updates/${label}"
stage_dir="${output_dir}/stage"
content_id="UP0001-OMWP00010_00-0000000000000000"
raw_pkg="${output_dir}/openmw-ps3-${label}-update.pkg"
final_pkg="${output_dir}/openmw-ps3-${label}-update.gnpdrm.pkg"
payload_manifest="${output_dir}/PAYLOAD-SHA256SUMS"
package_verification="${output_dir}/PACKAGE-VERIFICATION.json"
package_contents="${output_dir}/PACKAGE-CONTENTS.txt"

expected_eboot_sha256="ffc41c03ec41c5db14e518c37a2ed081cb5a02a5a4f98f37849196c0b6e9febf"
expected_config_sha256="82728ef082eea1b648ee85ee7f32b697e0eca60059f7fb57f3abdeddb8085977"
expected_icon0_sha256="16ae17996eded75bfbdc2027eb04c37823d418be44b649a7680a4511c50e98eb"
expected_icon1_sha256="1939bbb8cf760c424e74b28b46bdf03da72edb7a9a10eae5d38a37a25202bdfe"
expected_pic1_sha256="c896f183e465343facb72b3033cec37bba07366354fe3f046a8a8ebfe9659473"
expected_snd0_sha256="6e7cc57f8e126031262cd3cc10461a5e0ba6a85bb27d670233be31a58bbe8fe1"

case "${tested_stage}" in
  "${root}"/artifacts/diagnostics/*/stage) ;;
  *) printf 'Tested stage escaped diagnostics root: %s\n' "${tested_stage}" >&2; exit 1 ;;
esac
case "${output_dir}" in
  "${root}"/artifacts/updates/*) ;;
  *) printf 'Package output escaped updates root: %s\n' "${output_dir}" >&2; exit 1 ;;
esac
for completed_output in "${raw_pkg}" "${final_pkg}" \
    "${package_verification}" "${package_contents}"; do
  [[ ! -e "${completed_output}" ]] || {
    printf 'Refusing to replace existing package output: %s\n' \
      "${completed_output}" >&2
    exit 1
  }
done

python3 "${root}/tools/verify_toolchain.py" \
  --root "${PS3DEV}" \
  --lock "${root}/config/toolchain-lock.json" \
  --host-tools "${PS3_HOST_TOOLS}"

for required in \
    PARAM.SFO ICON0.PNG ICON1.PAM PIC1.PNG SND0.AT3 \
    USRDIR/EBOOT.BIN USRDIR/openmw/defaults.bin \
    USRDIR/openmw/openmw.cfg USRDIR/openmw/resources/version \
    USRDIR/config/openmw/settings.cfg \
    USRDIR/openmw/wp800-native-world-readback.enabled \
    USRDIR/openmw/wp810-content-memory.enabled; do
  [[ -s "${tested_stage}/${required}" ]] || {
    printf 'RPCS3-validated stage is incomplete: %s\n' "${required}" >&2
    exit 1
  }
done
if [[ -n "${required_session_sentinel}" ]]; then
  [[ -s "${tested_stage}${required_session_sentinel}" ]]
else
  [[ ! -e "${tested_stage}/USRDIR/openmw/wp894-single-player.enabled" ]]
fi
[[ ! -e "${tested_stage}/USRDIR/openmw/wp903-single-player-world-ab.enabled" ]]
[[ "$(sha256sum "${tested_manifest}" | awk '{print $1}')" == "${expected_manifest_sha256}" ]]
[[ "$(wc -l < "${tested_manifest}")" -eq "${expected_files}" ]]
(cd "${tested_stage}" && sha256sum --check --strict "${tested_manifest}" >/dev/null)
if find "${tested_stage}" -type l -print -quit | grep -q .; then
  printf 'Package stage must not contain symlinks or owner-content links\n' >&2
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
    printf 'Exact payload mismatch: %s bytes=%s sha256=%s\n' \
      "${relative}" "${actual_bytes}" "${actual_sha256}" >&2
    exit 1
  }
  grep -Fxq "${expected_sha256}  ./${relative}" "${tested_manifest}"
}

require_exact PARAM.SFO 1040 "${expected_sfo_sha256}"
require_exact USRDIR/EBOOT.BIN 18621088 "${expected_eboot_sha256}"
require_exact USRDIR/openmw/openmw.cfg 29597 "${expected_config_sha256}"
require_exact ICON0.PNG 32753 "${expected_icon0_sha256}"
require_exact ICON1.PAM 1302528 "${expected_icon1_sha256}"
require_exact PIC1.PNG 3482458 "${expected_pic1_sha256}"
require_exact SND0.AT3 742032 "${expected_snd0_sha256}"
grep -Fxq 'data="/app_home/userdata/openmw/owned-goty-v1/content"' \
  "${tested_stage}/USRDIR/openmw/openmw.cfg"
grep -Fxq 'start=Unknown Shipwreck, Cabin' \
  "${tested_stage}/USRDIR/openmw/openmw.cfg"
grep -Fxq 'tes3mp-host=192.168.7.5' \
  "${tested_stage}/USRDIR/openmw/openmw.cfg"
grep -Fxq 'tes3mp-port=25565' \
  "${tested_stage}/USRDIR/openmw/openmw.cfg"

blocked_payload="$(cd "${tested_stage}" && find . -type f \( \
  -iname '*.esm' -o -iname '*.esp' -o -iname '*.omwaddon' \
  -o -iname '*.omwgame' -o -iname '*.bsa' -o -iname '*.ba2' \
  \) -print | LC_ALL=C sort)"
[[ -z "${blocked_payload}" ]] || {
  printf 'Package stage contains game data:\n%s\n' "${blocked_payload}" >&2
  exit 1
}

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

[[ "$(find "${stage_dir}" -type f | wc -l)" -eq "${expected_files}" ]]
cp "${tested_manifest}" "${payload_manifest}"
(cd "${stage_dir}" && sha256sum --check --strict "${payload_manifest}" >/dev/null)

python3 "${PS3_HOST_TOOLS}/pkg.py" --contentid "${content_id}" \
  "${stage_dir}/" "${raw_pkg}"
verify_args=(
  --host-tools "${PS3_HOST_TOOLS}"
  --package "${raw_pkg}"
  --expected-content-id "${content_id}"
  --expected-items "${expected_items}"
  --expected-files "${expected_files}"
  --expected-directories "${expected_directories}"
  --expected-path /PARAM.SFO
  --expected-path /ICON0.PNG
  --expected-path /ICON1.PAM
  --expected-path /PIC1.PNG
  --expected-path /SND0.AT3
  --expected-path /USRDIR/EBOOT.BIN
  --expected-path /USRDIR/openmw/openmw.cfg
  --expected-path /USRDIR/openmw/wp800-native-world-readback.enabled
  --expected-path /USRDIR/openmw/wp810-content-memory.enabled
  --forbid-path /USRDIR/openmw/Morrowind.esm
  --forbid-path /USRDIR/openmw/Tribunal.esm
  --forbid-path /USRDIR/openmw/Bloodmoon.esm
  --forbid-path /USRDIR/openmw/wp903-single-player-world-ab.enabled
  --expected-file-prefix-sha256 "/PARAM.SFO=1040:${expected_sfo_sha256}"
  --expected-file-prefix-sha256 "/ICON0.PNG=32753:${expected_icon0_sha256}"
  --expected-file-prefix-sha256 "/ICON1.PAM=1302528:${expected_icon1_sha256}"
  --expected-file-prefix-sha256 "/PIC1.PNG=3482458:${expected_pic1_sha256}"
  --expected-file-prefix-sha256 "/SND0.AT3=742032:${expected_snd0_sha256}"
  --expected-file-prefix-sha256 "/USRDIR/EBOOT.BIN=18621088:${expected_eboot_sha256}"
  --expected-file-prefix-sha256 "/USRDIR/openmw/openmw.cfg=29597:${expected_config_sha256}"
  --output "${package_verification}"
  --contents-output "${package_contents}"
)
if [[ -n "${required_session_sentinel}" ]]; then
  verify_args+=(--expected-path "${required_session_sentinel}")
else
  verify_args+=(--forbid-path /USRDIR/openmw/wp894-single-player.enabled)
fi
python3 "${root}/tools/verify_ps3_raw_pkg.py" "${verify_args[@]}"

blocked_inventory="$(awk -F '\t' \
  'tolower($3) ~ /\.(esm|esp|omwaddon|omwgame|bsa|ba2)$/ { print $3 }' \
  "${package_contents}")"
[[ -z "${blocked_inventory}" ]]

cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"
sha256sum \
  "${root}/scripts/package-repaired-cabin-hardware-wp934-wp935.sh" \
  "${root}/tools/stage_repaired_cabin_hardware_wp934_wp935.py" \
  "${root}/tools/verify_ps3_raw_pkg.py" \
  "${PS3_HOST_TOOLS}/pkg.py" \
  "${stage_dir}/PARAM.SFO" "${stage_dir}/ICON0.PNG" \
  "${stage_dir}/ICON1.PAM" "${stage_dir}/PIC1.PNG" \
  "${stage_dir}/SND0.AT3" "${stage_dir}/USRDIR/EBOOT.BIN" \
  "${stage_dir}/USRDIR/openmw/openmw.cfg" \
  "${payload_manifest}" "${package_verification}" "${package_contents}" \
  "${raw_pkg}" "${final_pkg}" > "${output_dir}/SHA256SUMS"

package_bytes="$(stat -c %s "${final_pkg}")"
package_sha256="$(sha256sum "${final_pkg}" | awk '{print $1}')"
printf 'OPENMW_PS3_%s_HARDWARE package=%s bytes=%s sha256=%s eboot_sha256=%s files=%s icons=4 verified=1\n' \
  "${work_package^^}" "${final_pkg}" "${package_bytes}" "${package_sha256}" \
  "${expected_eboot_sha256}" "${expected_files}"
