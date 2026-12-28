#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# WP1340 was rejected and production restored to WP1339. Never report its
# host checks as passed unless the exact experimental sources are present.
python3 - "$root" <<'PY'
from pathlib import Path
import hashlib, json, sys
root = Path(sys.argv[1])
manifest = json.loads((root / 'reports/renderer/wp1340-unused-cache-source-v1.json').read_bytes())
for name, expected in manifest['source_sha256'].items():
    path = root / name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit('WP1340 candidate is not applied. Restore its pinned candidate snapshot in an isolated checkout first.')
name = 'tests/renderer/test_osg_resource_lowering.cpp'
expected = root / manifest['candidate_snapshot_root'] / name
assert (root / name).read_bytes() == expected.read_bytes(), 'WP1340 lifetime test is missing'
PY
bash "$root/scripts/check-uniform-query-wp1339.sh" "${1:?Expected new output directory}"
printf 'WP1340_HOST_REGRESSIONS_PASS\n'
