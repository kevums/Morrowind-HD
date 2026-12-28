#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$root"
python3 tools/build_movie_queue_v2_wp1417.py
export OPENMW_PS3_WP1316_OUTPUT_ROOT="$root/artifacts/diagnostics/wp1417-movie-queue-nativepack-v2"
export OPENMW_PS3_WP1316_RAW_NAME=openmw-wp1417-v2-raw.elf
expected="$(python3 -c 'import json; print(json.load(open("artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/candidate-identity.json"))["raw_sha256"])')"
bash scripts/finalize-native-particles-wp1316.sh "$expected" \
    > artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/finalize.log 2>&1
