#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
evidence_dir="${1:?Usage: scripts/verify-lz4-rpcs3.sh <RPCS3 evidence directory>}"
host_probe="${OPENMW_PS3_LZ4_HOST_PROBE:-${root}/build/wp370-contract-host/platform/ps3/deps/openmw_ps3_lz4_probe}"
evidence_dir="$(realpath "${evidence_dir}")"

case "${evidence_dir}" in
  "${root}"/reports/runtime/*) ;;
  *) printf 'Evidence must stay below %s/reports/runtime: %s\n' "${root}" "${evidence_dir}" >&2; exit 1 ;;
esac
[[ -x "${host_probe}" ]] || { printf 'Missing host verifier: %s\n' "${host_probe}" >&2; exit 1; }

block="${evidence_dir}/openmw_ps3_wp370_lz4_block.bin"
frame="${evidence_dir}/openmw_ps3_wp370_lz4_frame.bin"
[[ -f "${block}" ]] || { printf 'Missing PPU block stream: %s\n' "${block}" >&2; exit 1; }
[[ -f "${frame}" ]] || { printf 'Missing PPU frame stream: %s\n' "${frame}" >&2; exit 1; }

"${host_probe}" --verify-external "${block}" "${frame}"
sha256sum "${block}" "${frame}"
