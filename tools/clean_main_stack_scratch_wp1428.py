"""Remove only verified temporary copies from the two failed link audits."""
import json
from pathlib import Path
from build_main_stack_wp1428 import ROOT,BASE,BASE_SHA,digest

def main():
    assert digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    expected={Path(a['path']).name:a['sha256'] for a in base['archives']}
    expected['control.elf']=base['raw_sha256']
    expected['openmw-wp1428-v2-raw.elf']=digest(ROOT/'artifacts/diagnostics/wp1428-main-stack-nativepack-v2/openmw-wp1428-v2-raw.elf')
    allowed=Path('/home/kevums/.cache/openmw-ps3').resolve(strict=True)
    rows=[]; directories=[]
    for version in (1,2):
        directory=allowed/f'wp1428-main-stack-link-v{version}'
        assert directory.resolve(strict=True).parent==allowed and not directory.is_symlink()
        directories.append(directory)
        for p in directory.iterdir():
            assert p.is_file() and not p.is_symlink() and p.resolve().parent==directory
            assert p.name in expected and digest(p)==expected[p.name],str(p)
            rows.append(dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p)))
    out=ROOT/'reports/input/wp1428-scratch-cleanup-v1.json'; assert not out.exists()
    # Validate every target before deleting any of them. Retained nativepack
    # receipts and raw v2 candidate are not in these scratch directories.
    for row in rows: Path(row['path']).unlink()
    for p in directories: p.rmdir()
    out.write_text(json.dumps(dict(work_package='WP-1428',verified_deleted_copies=rows,
        reclaimed_bytes=sum(r['bytes'] for r in rows),failed_receipts_preserved=True),indent=2)+'\n')
    print('WP1428_SCRATCH_CLEANED bytes='+str(sum(r['bytes'] for r in rows)))

if __name__=='__main__': main()
