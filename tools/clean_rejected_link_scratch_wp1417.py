"""Remove only the four verified temporary archives from the rejected pre-link attempt."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRATCH=Path('/home/kevums/.cache/openmw-ps3/wp1417-movie-queue-link-v1')


def main():
    result=ROOT/'reports/input/wp1417-rejected-scratch-cleanup-v1.json';assert not result.exists()
    manifest=ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v1/candidate-identity.json'
    report=json.loads(manifest.read_bytes())
    assert not report['link_passed'] and report['inputs_unchanged'] and len(report['archives'])==4
    assert not (manifest.parent/'openmw-wp1417-v1-raw.elf').exists()
    expected=SCRATCH.resolve(strict=True)
    assert expected==Path('/home/kevums/.cache/openmw-ps3/wp1417-movie-queue-link-v1')
    rows=[];paths=[]
    for row in report['archives']:
        p=Path(row['path'])
        assert not p.is_symlink() and p.resolve(strict=True).parent==expected and p.suffix=='.a'
        actual=hashlib.sha256(p.read_bytes()).hexdigest();assert actual==row['sha256']
        paths.append(p);rows.append(dict(path=str(p),sha256=actual,bytes=p.stat().st_size))
    assert set(SCRATCH.iterdir())==set(paths) and len(set(paths))==4
    # Every resolved target was checked before any removal. No recursive delete.
    for p in paths:p.unlink()
    SCRATCH.rmdir()
    result.write_bytes((json.dumps(dict(work_package='WP-1417',failed_attempt='nativepack-v1',
        failed_attempt_identity_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
        removed_generated_archives=rows,freed_bytes=sum(r['bytes'] for r in rows),
        rejected_receipts_retained=True,source_objects_and_original_archives_untouched=True),indent=2)+'\n').encode())
    print('WP1417_REJECTED_SCRATCH_REMOVED files=4 bytes='+str(sum(r['bytes'] for r in rows)))


if __name__=='__main__':main()
