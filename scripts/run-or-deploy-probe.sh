#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
artifact_dir="${OPENMW_PS3_ARTIFACT_DIR:-${root}/artifacts/baseline/wp010-v0.1}"
self="${artifact_dir}/openmw_ps3_cxx20_probe.self"
eboot="${artifact_dir}/stage/USRDIR/EBOOT.BIN"

usage() {
  cat <<'EOF'
Usage:
  scripts/run-or-deploy-probe.sh print
  scripts/run-or-deploy-probe.sh rpcs3 /absolute/path/to/rpcs3[.exe]
  scripts/run-or-deploy-probe.sh hardware <ps3-host-or-ip>

RPCS3 logs are emulator evidence only. The hardware command requires ps3load
and a console already running the matching receiver; it does not alter firmware.
EOF
}

mode="${1:-print}"
case "${mode}" in
  print)
    usage
    printf '\nSELF: %s\nEBOOT: %s\n' "${self}" "${eboot}"
    ;;
  rpcs3)
    runner="${2:?RPCS3 executable path is required}"
    [[ -f "${eboot}" ]] || { printf 'Missing EBOOT: %s\n' "${eboot}" >&2; exit 1; }
    "${runner}" --no-gui "${eboot}"
    ;;
  hardware)
    host="${2:?PS3 host/IP is required}"
    [[ -f "${self}" ]] || { printf 'Missing SELF: %s\n' "${self}" >&2; exit 1; }
    command -v ps3load >/dev/null 2>&1 || { printf 'ps3load is unavailable\n' >&2; exit 1; }
    ps3load -a "${host}" "${self}"
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac
