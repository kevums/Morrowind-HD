"""Stage a diagnostic executable without producing an installable package."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    native_root = ART / 'wp1444-traversal-nativepack-v19'
    base = ART / 'wp1444-traversal-hardware-v5'
    out = ART / 'wp1444-traversal-diagnostic-v17'
    assert not out.exists()
    native = json.loads((native_root / 'candidate-identity.json').read_text())
    assert native['passed'] and native['inputs_unchanged'] and native['runtime_candidate']
    assert native['allocation_wrappers'] is False
    rows = {}
    for line in (base / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
        h, name = line.split('  ./')
        source = base / 'stage' / name
        assert digest(source) == h
        if name == 'USRDIR/EBOOT.BIN':
            source = native_root / 'EBOOT.BIN'
            h = native['eboot_sha256']
        destination = out / 'stage' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        assert digest(destination) == h
        rows[name] = h
    assert len(rows) == 401
    manifest = out / 'PAYLOAD-SHA256SUMS'
    manifest.write_text(''.join(h + '  ./' + n + '\n' for n, h in rows.items()))
    report = dict(passed=True, diagnostic_only=True, package_created=False, raw_payloads_verified=len(rows),
        eboot_sha256=native['eboot_sha256'],
        native_identity_sha256=digest(native_root / 'candidate-identity.json'),
        payload_manifest_sha256=digest(manifest), fresh_profile=native['fresh_profile'])
    (out / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
