"""Remove only the verified archive left by the rejected pre-link attempt."""
import json
from pathlib import Path

from prepare_map_sun_wp1420 import ROOT, digest


def main():
    failed = ROOT/'artifacts/diagnostics/wp1420-map-sun-nativepack-v1/candidate-identity.json'
    original = json.loads(failed.read_bytes())
    assert not original['link_passed'] and not original['full_control_relink_performed']
    assert original['inputs_unchanged'] and not original['changed_inputs']
    scratch = Path('/home/kevums/.cache/openmw-ps3/wp1420-map-sun-link-v1').resolve(strict=True)
    assert scratch.parent == Path('/home/kevums/.cache/openmw-ps3') and scratch.name == 'wp1420-map-sun-link-v1'
    expected = {Path(row['path']).resolve(strict=True): row['baseline_control_sha256'] for row in original['archives']}
    assert len(expected) == 1 and set(scratch.iterdir()) == set(expected)
    rows = []
    for path, h in expected.items():
        assert path.parent == scratch and path.is_file() and not path.is_symlink()
        assert digest(path) == h
        rows.append(dict(path=str(path), sha256=h, bytes=path.stat().st_size))
    for path in expected: path.unlink()
    scratch.rmdir()
    report = ROOT/'reports/renderer/wp1420-rejected-link-scratch-cleanup-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1420', removed=rows,
        bytes_reclaimed=sum(row['bytes'] for row in rows), failed_receipt_retained=True,
        failed_identity_sha256=digest(failed), originals_unchanged=True), indent=2)+'\n').encode())
    print('WP1420_SCRATCH_CLEAN files=1 bytes='+str(sum(row['bytes'] for row in rows)))


if __name__ == '__main__':
    main()
