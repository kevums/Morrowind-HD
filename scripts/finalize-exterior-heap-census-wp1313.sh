#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
output="${root}/artifacts/diagnostics/wp1313-exterior-heap-census-nativepack-v1"
raw="${output}/openmw-wp1313-v1-raw.elf"
linked="${output}/openmw-wp1313-v1-linked.elf"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
[[ -s "${raw}" && ! -e "${linked}" && ! -e "${output}/EBOOT.BIN" ]]
python3 - "${output}" <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
record = json.loads((root / 'relink-identity.json').read_text())
assert record['baseline_reproduced_exactly'] and record['unmodified_scene_object_reproduced']
assert hashlib.sha256((root / 'openmw-wp1313-v1-raw.elf').read_bytes()).hexdigest() == record['candidate_raw_sha256']
previous = json.loads((root.parent / 'wp1312-controller-reconnect-nativepack-v1/RESTORATION-RECHECK.json').read_text())
expected = {entry['path']: entry['expected_sha256'] for entry in previous['files']}
expected.update(record['authoritative_inputs_unchanged'])
checks = [{'path': path, 'expected_sha256': sha,
           'actual_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()}
          for path, sha in expected.items()]
for item in checks:
    item['passed'] = item['expected_sha256'] == item['actual_sha256']
result = {'files': checks, 'passed': all(item['passed'] for item in checks)}
(root / 'RESTORATION-RECHECK.json').write_text(json.dumps(result, indent=2) + '\n')
assert result['passed'], 'Authoritative input restoration failed'
print('WP1313_RESTORATION_PASS files=' + str(len(checks)))
PY
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${sdk}/ppu/bin/ppu-objdump" "${raw}"
cp "${raw}" "${linked}"
"${sdk}/ppu/bin/ppu-strip" "${linked}"
"${sdk}/bin/sprxlinker" "${linked}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
"${sdk}/bin/make_self_npdrm" "${linked}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${raw}" "${linked}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
cat "${output}/SHA256SUMS"
