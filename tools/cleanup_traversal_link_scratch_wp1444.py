"""Remove only WP1444's completed/rejected, reproducible link scratch copies."""
from pathlib import Path
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
CACHE=Path('/home/kevums/.cache/openmw-ps3').resolve(strict=True)


def main():
    closed=json.loads((ROOT/'reports/runtime/wp1444-traversal-candidate-0018/post-run-payload-audit.json').read_text())
    assert closed['selected_rpcs3_stopped'] and closed['passed']
    identity=json.loads((ROOT/'artifacts/diagnostics/wp1444-traversal-nativepack-v18/candidate-identity.json').read_text())
    assert identity['passed'] and identity['inputs_unchanged']
    report=[]
    for name in tuple('wp1444-traversal-link-v' + str(v) for v in (16,17)):
        target=CACHE/name
        assert target.resolve(strict=True)==target and target.parent==CACHE and not target.is_symlink()
        paths=list(target.rglob('*'))
        assert not any(p.is_symlink() for p in paths)
        assert all(p.resolve(strict=True).is_relative_to(target) for p in paths)
        # Refuse to remove an allocation directory that a live process still has open.
        for proc in Path('/proc').iterdir():
            if not proc.name.isdigit(): continue
            try:
                for descriptor in (proc/'fd').iterdir():
                    try: referenced=descriptor.resolve(strict=True)
                    except (FileNotFoundError,PermissionError,OSError): continue
                    assert not referenced.is_relative_to(target), ('Open scratch descriptor',descriptor)
            except (FileNotFoundError,PermissionError,ProcessLookupError): pass
        files=[p for p in paths if p.is_file()]
        report.append(dict(path=str(target),files=len(files),bytes=sum(p.stat().st_size for p in files)))
        shutil.rmtree(target)
        assert not target.exists()
    out=ROOT/'reports/input/wp1444-link-scratch-cleanup-v7.json'
    with out.open('x') as stream: json.dump(dict(removed=report,bytes_reclaimed=sum(r['bytes'] for r in report),
        retained='All source snapshots, objects, native ELF/EBOOT outputs, package audits and closed runtime evidence'),stream,indent=2)
    print(out.read_text())


if __name__=='__main__': main()
