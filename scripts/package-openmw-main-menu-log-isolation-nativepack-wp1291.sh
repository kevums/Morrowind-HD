#!/usr/bin/env bash
set -euo pipefail

root="${OPENMW_PS3_REPO_ROOT_OVERRIDE:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)}"
root="$(realpath "${root}")"
: "${PS3DEV:?PS3DEV must point at the pinned clean PS3 packaging toolchain root}"
output="${root}/artifacts/diagnostics/wp1291-main-menu-log-isolation-nativepack-v1"
source_linked="${root}/artifacts/diagnostics/wp1287-video-state-logging-nativepack-v1/openmw-wp1287-linked.elf"
linked_elf="${output}/openmw-wp1291-linked.elf"
patch_report="${output}/patch-report.json"
eboot="${output}/EBOOT.BIN"
content_id="UP0001-OMWP00010_00-0000000000000000"
expected_source_sha256="c1ad08b9011afde0149f6ba6d06dab6e632d239f9631fe9a1562b6c0ba764d53"
expected_linked_sha256="2e220064a392748ea2f80ec305c1324a98be275e8db3592cc4d468f23d9ff703"

case "${output}" in
  "${root}"/artifacts/diagnostics/wp1291-main-menu-log-isolation-nativepack-v1) ;;
  *) printf 'Unsafe WP1291 output: %s\n' "${output}" >&2; exit 1 ;;
esac
[[ ! -e "${output}" ]] || {
  printf 'WP1291 nativepack output already exists: %s\n' "${output}" >&2
  exit 1
}
[[ "$(sha256sum "${source_linked}" | cut -d' ' -f1)" == "${expected_source_sha256}" ]] || {
  printf 'WP1287 tested linked ELF drifted\n' >&2; exit 1
}

mkdir -p "${output}"
python3 "${root}/tools/patch_wp1287_linked_menu_logging_wp1291.py" \
  "${source_linked}" "${linked_elf}" --report "${patch_report}"
[[ "$(sha256sum "${linked_elf}" | cut -d' ' -f1)" == "${expected_linked_sha256}" ]] || {
  printf 'WP1291 patched linked ELF drifted\n' >&2; exit 1
}
[[ "$(stat -c %s "${linked_elf}")" == "55977320" ]]
opd_size="$(${PS3DEV}/ppu/bin/ppu-readelf -SW "${linked_elf}" \
  | awk '$2 == ".opd" { print $6 }')"
[[ "${opd_size}" == "280c08" ]] || {
  printf 'WP1291 unexpected .opd size: %s\n' "${opd_size}" >&2; exit 1
}
for marker in OPENMW_PS3_GAME_SHELL_BEGIN OPENMW_PS3_PREGAME_GATE \
  OPENMW_PS3_PREGAME_AUTOMATION OPENMW_PS3_RSX_INIT_STAGE \
  OPENMW_PS3_VIDEO_TRANSITION_STAGE OPENMW_PS3_VIDEO_CONFIRMATION \
  OPENMWPS3-W1291 openmw_ps3_w1291_rsx_init_trace.txt \
  openmw_ps3_w1291_video_transition_trace.txt \
  openmw_ps3_w1291_video_confirmation_trace.txt \
  openmw_ps3_wp1291_installed_runtime_root.txt; do
  strings "${linked_elf}" | grep -F "${marker}" >/dev/null || {
    printf 'WP1291 diagnostic marker missing: %s\n' "${marker}" >&2; exit 1
  }
done
for forbidden in OPENMWPS3-W1287 \
  wp1287-frame-packed-hardware-request.ignore0 \
  wp1287-1080p-side-by-side-ignore0.enabled \
  openmw_ps3_w1287_rsx_init_trace.txt \
  openmw_ps3_w1287_video_transition_trace.txt \
  openmw_ps3_w1287_video_confirmation_trace.txt; do
  if strings "${linked_elf}" | grep -F "${forbidden}" >/dev/null; then
    printf 'WP1291 stale state/log key remains: %s\n' "${forbidden}" >&2
    exit 1
  fi
done

python3 "${root}/tools/verify_ps3_inline_savres.py" \
  --objdump "${PS3DEV}/ppu/bin/ppu-objdump" "${linked_elf}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked_elf}"
"${PS3DEV}/bin/make_self_npdrm" "${linked_elf}" "${eboot}" "${content_id}"
[[ "$(stat -c %s "${eboot}")" == "18520256" ]]
sha256sum "${source_linked}" "${linked_elf}" "${eboot}" \
  > "${output}/SHA256SUMS"
printf 'WP1291_NATIVEPACK_COMPLETE output=%s opd_size=%s\n' \
  "${output}" "${opd_size}"
