#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
expected="${1:?pass the raw SHA-256 from the completed WP1314 build}"
output="${OPENMW_PS3_WP1314_OUTPUT_ROOT:-${root}/artifacts/diagnostics/wp1314-live-resource-cache-nativepack-v1}"
raw_name="${OPENMW_PS3_WP1314_RAW_NAME:-openmw-wp1314-v1-raw.elf}"
[[ "${raw_name}" != */* && "${raw_name}" == *-raw.elf ]] || {
    printf 'Expected a raw ELF basename ending in -raw.elf\n' >&2
    exit 1
}
raw="${output}/${raw_name}"
linked="${output}/${raw_name%-raw.elf}-linked.elf"
sdk=/home/kevums/.local/ps3dev-gcc13-da9c7f75
[[ "$(sha256sum "${raw}" | cut -d' ' -f1)" == "${expected}" ]]
[[ ! -e "${linked}" && ! -e "${output}/EBOOT.BIN" ]]
python3 - "${output}" "${root}/artifacts/diagnostics/wp1312-controller-reconnect-nativepack-v1/RESTORATION-RECHECK.json" <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
previous = json.loads(Path(sys.argv[2]).read_text())
expected = {entry['path']: entry['expected_sha256'] for entry in previous['files']}
source = '/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source/'
expected[source + 'components/resource/objectcache.hpp'] = '19d06ae59a0ffc4d24181820c22cae61ff734abb707b57f4321cc4ff6d1fdfbf'
expected[source + 'apps/openmw/mwworld/scene.cpp'] = 'c8c5fefe9b59bd8e2caabca0a7734848a43d09f8138d2b4495f26a1870380185'
checks = [{'path': path, 'expected_sha256': sha,
           'actual_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()}
          for path, sha in expected.items()]
for item in checks:
    item['passed'] = item['expected_sha256'] == item['actual_sha256']
result = {'files': checks, 'passed': all(item['passed'] for item in checks),
          'openmw_compilation_objects_advanced_to_candidate': True}
(root / 'RESTORATION-RECHECK.json').write_text(json.dumps(result, indent=2) + '\n')
assert result['passed'], 'Authoritative input restoration failed'
print('WP1314_RESTORATION_PASS files=' + str(len(checks)))
PY
python3 "${root}/tools/verify_ps3_inline_savres.py" --objdump "${sdk}/ppu/bin/ppu-objdump" "${raw}"
cp "${raw}" "${linked}"
"${sdk}/ppu/bin/ppu-strip" "${linked}"
"${sdk}/bin/sprxlinker" "${linked}"
python3 "${root}/tools/verify_ps3_linked_elf_import_table.py" "${linked}"
"${sdk}/bin/make_self_npdrm" "${linked}" "${output}/EBOOT.BIN" UP0001-OMWP00010_00-0000000000000000
sha256sum "${raw}" "${linked}" "${output}/EBOOT.BIN" > "${output}/SHA256SUMS"
cat "${output}/SHA256SUMS"
