#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1287-video-state-logging-nativepack-v1"
source_elf="${root}/artifacts/diagnostics/wp1214-software-cursor-nativepack-v1/openmw-wp1214-v1-raw.elf"
raw_elf="${output}/openmw-wp1287-v1-raw.elf"
patch_report="${output}/patch-report.json"
linked_elf="${output}/openmw-wp1287-linked.elf"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_source_sha256="8b9b59cc17ba0c241bcf0abce6609bf7de48013e73a3e74b4d426744a224f9e7"
expected_raw_sha256="e2ea083962e879d5147860660c4cd3164f6434c2574f6dc723da7821c8e1ce02"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1287-video-state-logging-nativepack-v1) ;;
  *) printf 'Unsafe WP1287 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1287 nativepack output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_elf}" | cut -d' ' -f1)" == "${expected_source_sha256}" ]] || {
  printf 'WP1214 raw ELF drifted\n' >&2; exit 1
}

mkdir -p "${output}"
python3 "${root}/tools/patch_wp1214_video_state_logging_wp1287.py" \
  "${source_elf}" "${raw_elf}" --report "${patch_report}"
[[ "$(sha256sum "${raw_elf}" | cut -d' ' -f1)" == "${expected_raw_sha256}" ]] || {
  printf 'WP1287 patched raw ELF drifted\n' >&2; exit 1
}
[[ "$(stat -c %s "${raw_elf}")" == "94583416" ]]
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${raw_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1287 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_GAME_SHELL_BEGIN OPENMW_PS3_PREGAME_GATE \
  OPENMW_PS3_RSX_INIT_STAGE OPENMW_PS3_VIDEO_TRANSITION_STAGE \
  OPENMW_PS3_VIDEO_CONFIRMATION OPENMWPS3-W1287 \
  openmw_ps3_w1287_rsx_init_trace.txt \
  openmw_ps3_w1287_video_transition_trace.txt \
  openmw_ps3_w1287_video_confirmation_trace.txt \
  openmw_ps3_wp1287_installed_runtime_root.txt; do
  strings "${raw_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1287 diagnostic marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
for forbidden in OPENMWPS3-INPUT \
  wp1204-frame-packed-hardware-request.enabled \
  wp1205-1080p-side-by-side-request.enabled \
  openmw_ps3_wp936_rsx_init_trace.txt \
  openmw_ps3_wp938_video_transition_trace.txt \
  openmw_ps3_wp940_video_confirmation_trace.txt; do
  if strings "${raw_elf}" | grep -F "${forbidden}" >/dev/null; then
    printf 'WP1287 stale state/log key remains: %s\n' "${forbidden}" >&2
    exit 1
  fi
done

python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${raw_elf}"
cp "${raw_elf}" "${linked_elf}"
"${PS3DEV}/ppu/bin/ppu-strip" "${linked_elf}"
"${PS3DEV}/bin/sprxlinker" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
sha256sum "${source_elf}" "${raw_elf}" "${linked_elf}" "${eboot}" \
  > "${output}/SHA256SUMS"
printf 'WP1287_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
