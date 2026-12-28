#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

work_package="${OPENMW_PS3_PHYSICAL_WORK_PACKAGE:-WP939}"
label="${OPENMW_PS3_PHYSICAL_LABEL:-wp939-v1.75-single-player-video-handoff}"
tested_root="${OPENMW_PS3_PHYSICAL_TESTED_ROOT:-${root}/artifacts/diagnostics/wp939-single-player-video-handoff-hardware}"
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

expected_manifest_sha256="${OPENMW_PS3_PHYSICAL_MANIFEST_SHA256:-0f0e6cbb59c2437d42cb73dae69920073013f599d856390382bb080e150ac40a}"
expected_sfo_sha256="${OPENMW_PS3_PHYSICAL_SFO_SHA256:-dda063924dcfecc9124e1090d7342c1d8aac0b9920d5661debe58d3588ffb317}"
expected_eboot_sha256="${OPENMW_PS3_PHYSICAL_EBOOT_SHA256:-f3f4fbd0d138b89ca89981c49c1ab6a03b984d122dd8b095bde05188fcbf4ed7}"
expected_config_sha256="${OPENMW_PS3_PHYSICAL_CONFIG_SHA256:-8a024f94bcedbc40abdeb64936ce7a38fcb565ad492343e1401a5f963b08faca}"
expected_eboot_bytes="${OPENMW_PS3_PHYSICAL_EBOOT_BYTES:-18621008}"
expected_config_bytes="${OPENMW_PS3_PHYSICAL_CONFIG_BYTES:-29589}"
expected_managed_config_sha256="${OPENMW_PS3_PHYSICAL_MANAGED_CONFIG_SHA256:-}"
stage_tool="${OPENMW_PS3_PHYSICAL_STAGE_TOOL:-${root}/tools/stage_physical_video_handoff_wp939.py}"
package_entry_script="${OPENMW_PS3_PHYSICAL_PACKAGE_SCRIPT:-${root}/scripts/package-physical-video-handoff-wp939.sh}"
variant_sentinel="${OPENMW_PS3_PHYSICAL_VARIANT_SENTINEL:-}"
forbid_paths="${OPENMW_PS3_PHYSICAL_FORBID_PATHS:-}"
native_menu_mode="${OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE:-0}"
expected_config_line="${OPENMW_PS3_PHYSICAL_EXPECTED_CONFIG_LINE:-start=Unknown Shipwreck, Cabin}"
runtime_root="${OPENMW_PS3_PHYSICAL_RUNTIME_ROOT:-/app_home}"
expected_selector_sha256="4d3471b74d89baf4e9e6787f4716d1ceff2912ad931972cb276ef67f29587164"
expected_icon0_sha256="16ae17996eded75bfbdc2027eb04c37823d418be44b649a7680a4511c50e98eb"
expected_icon1_sha256="1939bbb8cf760c424e74b28b46bdf03da72edb7a9a10eae5d38a37a25202bdfe"
expected_pic1_sha256="c896f183e465343facb72b3033cec37bba07366354fe3f046a8a8ebfe9659473"
expected_snd0_sha256="6e7cc57f8e126031262cd3cc10461a5e0ba6a85bb27d670233be31a58bbe8fe1"
expected_files="${OPENMW_PS3_PHYSICAL_EXPECTED_FILES:-373}"
expected_directories="${OPENMW_PS3_PHYSICAL_EXPECTED_DIRECTORIES:-63}"
expected_items="${OPENMW_PS3_PHYSICAL_EXPECTED_ITEMS:-436}"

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
    USRDIR/openmw/wp894-single-player.enabled; do
  [[ -s "${tested_stage}/${required}" ]] || {
    printf 'RPCS3-derived validated stage is incomplete: %s\n' "${required}" >&2
    exit 1
  }
done
profile_expected_args=()
profile_sum_paths=()
if [[ "${native_menu_mode}" == "1" ]]; then
  [[ ! -e "${tested_stage}/USRDIR/openmw/session-mode.txt" ]]
  [[ ! -e "${tested_stage}/USRDIR/openmw/wp810-content-memory.enabled" ]]
  profile_expected_args+=(
    --expected-path /USRDIR/openmw/wp800-native-world-readback.enabled
    --expected-path /USRDIR/openmw/wp894-single-player.enabled
    --forbid-path /USRDIR/openmw/session-mode.txt
    --forbid-path /USRDIR/openmw/wp810-content-memory.enabled
  )
elif [[ "${native_menu_mode}" == "0" ]]; then
  for required in \
      USRDIR/openmw/session-mode.txt \
      USRDIR/openmw/wp810-content-memory.enabled; do
    [[ -s "${tested_stage}/${required}" ]] || {
      printf 'RPCS3-derived validated stage is incomplete: %s\n' "${required}" >&2
      exit 1
    }
  done
  [[ "$(cat "${tested_stage}/USRDIR/openmw/session-mode.txt")" == "single-player" ]]
  profile_expected_args+=(
    --expected-path /USRDIR/openmw/session-mode.txt
    --expected-path /USRDIR/openmw/wp800-native-world-readback.enabled
    --expected-path /USRDIR/openmw/wp810-content-memory.enabled
    --expected-path /USRDIR/openmw/wp894-single-player.enabled
    --expected-file-prefix-sha256 "/USRDIR/openmw/session-mode.txt=14:${expected_selector_sha256}"
  )
  profile_sum_paths+=("${tested_stage}/USRDIR/openmw/session-mode.txt")
else
  printf 'Unsupported OPENMW_PS3_PHYSICAL_NATIVE_MENU_MODE: %s\n' \
    "${native_menu_mode}" >&2
  exit 1
fi
variant_expected_args=()
if [[ -n "${variant_sentinel}" ]]; then
  [[ "${variant_sentinel}" == USRDIR/openmw/*.enabled ]]
  [[ -s "${tested_stage}/${variant_sentinel}" ]] || {
    printf 'RPCS3-derived validated stage is missing variant sentinel: %s\n' \
      "${variant_sentinel}" >&2
    exit 1
  }
  variant_expected_args+=(--expected-path "/${variant_sentinel}")
fi
variant_forbid_args=()
if [[ -n "${forbid_paths}" ]]; then
  IFS=':' read -r -a forbidden_relative_paths <<< "${forbid_paths}"
  for forbidden_relative_path in "${forbidden_relative_paths[@]}"; do
    [[ "${forbidden_relative_path}" == USRDIR/openmw/*.enabled ]] || {
      printf 'Unsupported forbidden sentinel path: %s\n' \
        "${forbidden_relative_path}" >&2
      exit 1
    }
    [[ ! -e "${tested_stage}/${forbidden_relative_path}" ]] || {
      printf 'Forbidden sentinel remains in tested stage: %s\n' \
        "${forbidden_relative_path}" >&2
      exit 1
    }
    variant_forbid_args+=(--forbid-path "/${forbidden_relative_path}")
  done
fi
managed_config_expected_args=()
if [[ -n "${expected_managed_config_sha256}" ]]; then
  managed_config_path="${tested_stage}/USRDIR/config/openmw/openmw.cfg"
  [[ -s "${managed_config_path}" ]]
  managed_config_expected_args+=(
    --expected-path /USRDIR/config/openmw/openmw.cfg
    --expected-file-prefix-sha256 "/USRDIR/config/openmw/openmw.cfg=1:${expected_managed_config_sha256}"
  )
  profile_sum_paths+=("${managed_config_path}")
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
require_exact USRDIR/EBOOT.BIN "${expected_eboot_bytes}" "${expected_eboot_sha256}"
require_exact USRDIR/openmw/openmw.cfg "${expected_config_bytes}" "${expected_config_sha256}"
if [[ -n "${expected_managed_config_sha256}" ]]; then
  require_exact USRDIR/config/openmw/openmw.cfg 1 "${expected_managed_config_sha256}"
fi
if [[ "${native_menu_mode}" == "0" ]]; then
  require_exact USRDIR/openmw/session-mode.txt 14 "${expected_selector_sha256}"
fi
require_exact ICON0.PNG 32753 "${expected_icon0_sha256}"
require_exact ICON1.PAM 1302528 "${expected_icon1_sha256}"
require_exact PIC1.PNG 3482458 "${expected_pic1_sha256}"
require_exact SND0.AT3 742032 "${expected_snd0_sha256}"
grep -Fq "data=\"${runtime_root}/userdata/openmw/owned-goty-v1/content\"" \
  "${tested_stage}/USRDIR/openmw/openmw.cfg"
if [[ "${runtime_root}" != "/app_home" ]]; then
  ! grep -Fq '/app_home' "${tested_stage}/USRDIR/openmw/openmw.cfg"
fi
grep -Fq "${expected_config_line}" \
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
python3 "${root}/tools/verify_ps3_raw_pkg.py" \
  --host-tools "${PS3_HOST_TOOLS}" \
  --package "${raw_pkg}" \
  --expected-content-id "${content_id}" \
  --expected-items "${expected_items}" \
  --expected-files "${expected_files}" \
  --expected-directories "${expected_directories}" \
  --expected-path /PARAM.SFO \
  --expected-path /ICON0.PNG \
  --expected-path /ICON1.PAM \
  --expected-path /PIC1.PNG \
  --expected-path /SND0.AT3 \
  --expected-path /USRDIR/EBOOT.BIN \
  --expected-path /USRDIR/openmw/openmw.cfg \
  "${profile_expected_args[@]}" \
  "${managed_config_expected_args[@]}" \
  "${variant_expected_args[@]}" \
  "${variant_forbid_args[@]}" \
  --forbid-path /USRDIR/openmw/Morrowind.esm \
  --forbid-path /USRDIR/openmw/Tribunal.esm \
  --forbid-path /USRDIR/openmw/Bloodmoon.esm \
  --forbid-path /USRDIR/openmw/wp903-single-player-world-ab.enabled \
  --expected-file-prefix-sha256 "/PARAM.SFO=1040:${expected_sfo_sha256}" \
  --expected-file-prefix-sha256 "/ICON0.PNG=32753:${expected_icon0_sha256}" \
  --expected-file-prefix-sha256 "/ICON1.PAM=1302528:${expected_icon1_sha256}" \
  --expected-file-prefix-sha256 "/PIC1.PNG=3482458:${expected_pic1_sha256}" \
  --expected-file-prefix-sha256 "/SND0.AT3=742032:${expected_snd0_sha256}" \
  --expected-file-prefix-sha256 "/USRDIR/EBOOT.BIN=${expected_eboot_bytes}:${expected_eboot_sha256}" \
  --expected-file-prefix-sha256 "/USRDIR/openmw/openmw.cfg=${expected_config_bytes}:${expected_config_sha256}" \
  --output "${package_verification}" \
  --contents-output "${package_contents}"

blocked_inventory="$(awk -F '\t' \
  'tolower($3) ~ /\.(esm|esp|omwaddon|omwgame|bsa|ba2)$/ { print $3 }' \
  "${package_contents}")"
[[ -z "${blocked_inventory}" ]]

cp "${raw_pkg}" "${final_pkg}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"
package_scripts=("${root}/scripts/package-physical-video-handoff-wp939.sh")
if [[ "${package_entry_script}" != "${package_scripts[0]}" ]]; then
  package_scripts+=("${package_entry_script}")
fi
package_sum_paths=(
  "${package_scripts[@]}"
  "${stage_tool}" \
  "${root}/tools/verify_ps3_raw_pkg.py" \
  "${PS3_HOST_TOOLS}/pkg.py" \
  "${stage_dir}/PARAM.SFO" "${stage_dir}/ICON0.PNG" \
  "${stage_dir}/ICON1.PAM" "${stage_dir}/PIC1.PNG" \
  "${stage_dir}/SND0.AT3" "${stage_dir}/USRDIR/EBOOT.BIN" \
  "${stage_dir}/USRDIR/openmw/openmw.cfg"
  "${profile_sum_paths[@]}"
  "${payload_manifest}" "${package_verification}" "${package_contents}" \
  "${raw_pkg}" "${final_pkg}"
)
sha256sum "${package_sum_paths[@]}" > "${output_dir}/SHA256SUMS"

package_bytes="$(stat -c %s "${final_pkg}")"
package_sha256="$(sha256sum "${final_pkg}" | awk '{print $1}')"
printf 'OPENMW_PS3_%s_HARDWARE package=%s bytes=%s sha256=%s eboot_sha256=%s files=%s icons=4 verified=1\n' \
  "${work_package}" \
  "${final_pkg}" "${package_bytes}" "${package_sha256}" \
  "${expected_eboot_sha256}" "${expected_files}"
