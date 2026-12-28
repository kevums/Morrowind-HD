"""Discard older WP1444 build outputs after the replacement package is verified.

Keep sources, objects, identity manifests, logs, nativepack v18 (the comparison
control), v19 (the delivered candidate), and all user files. No directory removal.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    receipt = ROOT/'reports/input/wp1444-hardware-package-v6.json'
    package = json.loads(receipt.read_text())
    assert package['passed'] and package['rpcs3_run']
    # The report can contain a WSL spelling when this tool is run on Windows.
    final = ROOT/'artifacts/updates/wp1444-v2.71-traversal-r6/openmw-ps3-wp1444-v2.71-traversal-r6-update.gnpdrm.pkg'
    assert sha(final) == package['final_package_sha256']
    closed = json.loads((ROOT/'reports/runtime/wp1444-traversal-candidate-0020/post-run-payload-audit.json').read_text())
    assert closed['passed'] and closed['selected_rpcs3_stopped']
    report = ROOT/'reports/input/wp1444-superseded-binary-cleanup.json'
    assert not report.exists()
    candidates = []
    for version in range(1,18):
        directory = ART/f'wp1444-traversal-nativepack-v{version}'
        assert directory.resolve(strict=True).parent == ART.resolve(strict=True)
        assert not directory.is_symlink()
        identity_path = directory/'candidate-identity.json'
        if not identity_path.is_file():
            continue
        identity = json.loads(identity_path.read_text())
        for name,key in [('EBOOT.BIN','eboot_sha256'),
                         ('openmw-wp1444-raw.elf','raw_sha256'),
                         ('openmw-wp1444-runtime-linked.elf','linked_sha256')]:
            path = directory/name
            if not path.is_file():
                continue
            assert not path.is_symlink() and path.resolve(strict=True).parent == directory.resolve(strict=True)
            checksum = sha(path)
            assert checksum == identity[key], path
            candidates.append(dict(path=str(path),sha256=checksum,bytes=path.stat().st_size))
    # Validate the complete set before the first deletion.
    for row in candidates:
        path = Path(row['path'])
        assert sha(path) == row['sha256']
        path.unlink()
    with report.open('x') as stream:
        json.dump(dict(passed=True,removed=candidates,
                       reclaimed_bytes=sum(r['bytes'] for r in candidates),
                       preserved_nativepacks=[18,19],user_files_touched=False),stream,indent=2)
    print('Removed',len(candidates),'superseded binary outputs;',
          sum(r['bytes'] for r in candidates),'bytes reclaimed')


if __name__ == '__main__': main()
