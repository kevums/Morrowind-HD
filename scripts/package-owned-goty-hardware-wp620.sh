#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${OPENMW_PS3_OWNED_GOTY_DIR:?Set OPENMW_PS3_OWNED_GOTY_DIR to the Kevin-owned Morrowind install or Data Files directory}"
: "${PS3DEV:?PS3DEV must point at the pinned GCC 13 PS3 toolchain root}"
: "${PS3_HOST_TOOLS:?PS3_HOST_TOOLS must point at the pinned packaging tools}"

owned_goty_dir="$(realpath "${OPENMW_PS3_OWNED_GOTY_DIR}")"
label="${OPENMW_PS3_OWNED_CONTENT_LABEL:-wp620-owned-goty-hardware-supplement}"
output_dir="${OPENMW_PS3_OWNED_CONTENT_OUTPUT_DIR:-${root}/artifacts/owned-content/${label}}"
output_dir="$(realpath -m "${output_dir}")"
profile="${root}/config/content-profile-goty-hardware-v1.json"
reference_audit="${root}/reports/content/wp515-local-goty-content-audit.json"
content_tool="${root}/tools/ps3_content_tool.py"
engine_stage="${OPENMW_PS3_ENGINE_STAGE:-${root}/artifacts/updates/wp615-v1.16-presentation-filter-handoff/stage}"
engine_stage="$(realpath "${engine_stage}")"
content_id="UP0001-OMWP00010_00-0000000000000000"
temporary_root="${output_dir}/.package-stage"
content_stage="${temporary_root}/content-stage"
package_stage="${temporary_root}/package-stage"
lock="${output_dir}/goty-content-lock.json"
verification="${output_dir}/goty-stage-verification.json"
payload_manifest="${output_dir}/PAYLOAD-SHA256SUMS"
final_pkg="${output_dir}/openmw-ps3-${label}.gnpdrm.pkg"
optimized_pkg_tool="${temporary_root}/pkg-bytearray.py"
package_contents="${output_dir}/PACKAGE-CONTENTS.txt"
package_verification="${output_dir}/PACKAGE-VERIFICATION.json"
retained_config="${output_dir}/openmw-goty.cfg"
installed_layout_verification="${output_dir}/INSTALLED-LAYOUT-VERIFICATION.json"
build_input_sums="${output_dir}/BUILD-INPUT-SHA256SUMS"

case "${output_dir}" in
  "${root}"/artifacts/owned-content/*) ;;
  *) printf 'Owned content output must stay below %s/artifacts/owned-content: %s\n' \
       "${root}" "${output_dir}" >&2; exit 1 ;;
esac
case "${temporary_root}" in
  "${output_dir}"/.package-stage) ;;
  *) printf 'Refusing unsafe temporary package path: %s\n' "${temporary_root}" >&2; exit 1 ;;
esac

python3 "${root}/tools/verify_toolchain.py" \
    --root "${PS3DEV}" \
    --lock "${root}/config/toolchain-lock.json" \
    --host-tools "${PS3_HOST_TOOLS}"

[[ -d "${owned_goty_dir}" ]] || {
    printf 'Owned GOTY directory is missing: %s\n' "${owned_goty_dir}" >&2
    exit 1
}
[[ -s "${profile}" && -s "${reference_audit}" && -s "${content_tool}" ]] || {
    printf 'Owned content profile/tool is missing\n' >&2
    exit 1
}
[[ -s "${engine_stage}/USRDIR/EBOOT.BIN" \
    && -s "${engine_stage}/USRDIR/openmw/openmw.cfg" ]] || {
    printf 'WP-615 v1.16 engine stage is incomplete: %s\n' \
        "${engine_stage}" >&2
    exit 1
}

mkdir -p "${output_dir}"
rm -rf "${temporary_root}"
rm -f "${final_pkg}"

python3 "${content_tool}" audit \
    --profile "${profile}" \
    --source "goty=${owned_goty_dir}" \
    --output "${lock}"
python3 - "${lock}" "${reference_audit}" <<'PY'
import json
import sys
from pathlib import Path

current = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
reference = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))

def goty(report):
    matches = [item for item in report["components"] if item["id"] == "goty"]
    if len(matches) != 1:
        raise SystemExit("owned GOTY audit must contain exactly one goty component")
    return matches[0]

current_goty = goty(current)
reference_goty = goty(reference)
for field in ("files", "bytes", "tree_sha256", "required_goty_files"):
    if current_goty.get(field) != reference_goty.get(field):
        raise SystemExit(f"owned GOTY differs from the pinned WP-515 audit: {field}")
PY
python3 "${content_tool}" stage \
    --profile "${profile}" \
    --lock "${lock}" \
    --source "goty=${owned_goty_dir}" \
    --data-path /app_home/userdata/openmw/owned-goty-v1/content \
    --output "${content_stage}"
python3 "${content_tool}" verify \
    --stage "${content_stage}" \
    --output "${verification}"
cp "${content_stage}/openmw.cfg" "${retained_config}"

mkdir -p \
    "${package_stage}/USRDIR/config/openmw" \
    "${package_stage}/USRDIR/userdata/openmw"
mv "${content_stage}" \
    "${package_stage}/USRDIR/userdata/openmw/owned-goty-v1"
cp "${retained_config}" \
    "${package_stage}/USRDIR/config/openmw/openmw.cfg"

python3 "${PS3_HOST_TOOLS}/sfo.py" \
    --title "OpenMW PS3 Game Shell" --appid OMWP00010 \
    -f "${root}/config/param-openmw-game-shell.xml" \
    "${package_stage}/PARAM.SFO"

grep -Fxq 'data="/app_home/userdata/openmw/owned-goty-v1/content"' \
    "${package_stage}/USRDIR/config/openmw/openmw.cfg"
for required in \
    Morrowind.esm Morrowind.bsa \
    Tribunal.esm Tribunal.bsa \
    Bloodmoon.esm Bloodmoon.bsa; do
    [[ -s "${package_stage}/USRDIR/userdata/openmw/owned-goty-v1/content/${required}" ]] || {
        printf 'Package stage is missing %s\n' "${required}" >&2
        exit 1
    }
done
[[ ! -e "${package_stage}/USRDIR/EBOOT.BIN" ]] || {
    printf 'Owner content supplement must not replace EBOOT.BIN\n' >&2
    exit 1
}

(cd "${package_stage}" && find . -type f -print0 | LC_ALL=C sort -z \
    | xargs -0 sha256sum) > "${payload_manifest}"
payload_files="$(find "${package_stage}" -type f | wc -l)"
content_files="$(find "${package_stage}/USRDIR/userdata/openmw/owned-goty-v1/content" -type f | wc -l)"
[[ "${content_files}" -eq 7212 ]] || {
    printf 'Owned GOTY content count changed: expected=7212 actual=%s\n' \
        "${content_files}" >&2
    exit 1
}
[[ "${payload_files}" -eq 7216 ]] || {
    printf 'Owned supplement payload count changed: expected=7216 actual=%s\n' \
        "${payload_files}" >&2
    exit 1
}

python3 "${root}/tools/optimize_ps3_pkg.py" \
    --source "${PS3_HOST_TOOLS}/pkg.py" \
    --output "${optimized_pkg_tool}"
PYTHONPATH="${PS3_HOST_TOOLS}${PYTHONPATH:+:${PYTHONPATH}}" \
python3 "${optimized_pkg_tool}" --contentid "${content_id}" \
    "${package_stage}/" "${final_pkg}"
python3 "${root}/tools/verify_ps3_raw_pkg.py" \
    --host-tools "${PS3_HOST_TOOLS}" \
    --package "${final_pkg}" \
    --expected-content-id "${content_id}" \
    --expected-items 7347 \
    --expected-files 7216 \
    --expected-directories 131 \
    --expected-path /PARAM.SFO \
    --expected-path /USRDIR/config/openmw/openmw.cfg \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Morrowind.esm \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Morrowind.bsa \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Tribunal.esm \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Tribunal.bsa \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Bloodmoon.esm \
    --expected-path /USRDIR/userdata/openmw/owned-goty-v1/content/Bloodmoon.bsa \
    --forbid-path /USRDIR/EBOOT.BIN \
    --output "${package_verification}" \
    --contents-output "${package_contents}"
python3 "${root}/tools/verify_ps3_installed_content_layout.py" \
    --engine-stage "${engine_stage}" \
    --package-contents "${package_contents}" \
    --owner-config "${retained_config}" \
    --content-lock "${lock}" \
    --payload-manifest "${payload_manifest}" \
    --expected-data-root /app_home/userdata/openmw/owned-goty-v1/content \
    --output "${installed_layout_verification}"
"${PS3DEV}/bin/package_finalize" "${final_pkg}"
sha256sum "${profile}" "${content_tool}" \
    "${root}/tools/optimize_ps3_pkg.py" \
    "${root}/tools/verify_ps3_raw_pkg.py" \
    "${root}/tools/verify_ps3_installed_content_layout.py" \
    "${root}/scripts/package-owned-goty-hardware-wp620.sh" \
    "${lock}" "${verification}" \
    "${PS3_HOST_TOOLS}/pkg.py" "${optimized_pkg_tool}" \
    "${package_stage}/PARAM.SFO" \
    "${package_stage}/USRDIR/config/openmw/openmw.cfg" \
    "${package_stage}/USRDIR/userdata/openmw/owned-goty-v1/ps3-content-manifest.json" \
    "${retained_config}" "${payload_manifest}" \
    "${package_contents}" "${package_verification}" \
    "${installed_layout_verification}" \
    "${final_pkg}" \
    > "${build_input_sums}"

package_bytes="$(stat -c %s "${final_pkg}")"
package_sha256="$(sha256sum "${final_pkg}" | awk '{print $1}')"
rm -rf "${temporary_root}"
sha256sum "${profile}" "${content_tool}" \
    "${root}/tools/optimize_ps3_pkg.py" \
    "${root}/tools/verify_ps3_raw_pkg.py" \
    "${root}/tools/verify_ps3_installed_content_layout.py" \
    "${root}/scripts/package-owned-goty-hardware-wp620.sh" \
    "${lock}" "${verification}" \
    "${PS3_HOST_TOOLS}/pkg.py" "${retained_config}" \
    "${payload_manifest}" "${package_contents}" \
    "${package_verification}" "${installed_layout_verification}" \
    "${build_input_sums}" "${final_pkg}" \
    > "${output_dir}/SHA256SUMS"
printf 'OPENMW_PS3_OWNED_GOTY_SUPPLEMENT package=%s bytes=%s sha256=%s content_files=%s payload_files=%s stage_removed=1\n' \
    "${final_pkg}" "${package_bytes}" "${package_sha256}" \
    "${content_files}" "${payload_files}"
