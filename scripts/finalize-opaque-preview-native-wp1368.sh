#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="$(realpath "${1:?Expected completed nativepack directory}")"
expected="${2:?Expected raw ELF SHA-256 from completed native link}"
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$output"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1368-v1-raw.elf
bash "$root/scripts/finalize-native-particles-wp1316.sh" "$expected"
