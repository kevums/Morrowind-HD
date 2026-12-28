"""Freeze the same diagnostic actor setup for both current renderer executables."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked, derivations, fixtures = {}, [], {}

    def watch(path, expected=None):
        path=Path(path).resolve(strict=True)
        value=hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value
        return path

    def digest(path): return checked[str(watch(path))]
    def load(path): return json.loads(watch(path).read_bytes())

    seal=load(ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json')
    assert seal['linked_candidate_sealed'] and seal['bounded_observations_verified']
    for path,value in seal['checked_files_sha256'].items(): watch(path,value)
    source_fixture=ROOT/'artifacts/diagnostics/wp1408-uniform-candidate-payload-v1'
    startup_name='USRDIR/openmw/wp1310-seyda-neen-startup.txt'
    source=watch(source_fixture/'stage'/startup_name,
        '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f')
    original=source.read_bytes()
    assert original.startswith(b'set gamehour to 12\n') and b'ToggleAI' not in original
    static=b'ToggleAI\n'+original
    fixture=ROOT/'tests/fixtures/wp1409-static-actors-dagger.txt'
    assert not fixture.exists()
    fixture.write_bytes(static)
    startup_hash=digest(fixture)

    def derive(source,output,edits):
        text=watch(ROOT/source).read_text()
        changes=[]
        for old,new in edits:
            count=text.count(old)
            assert count,(source,old)
            text=text.replace(old,new)
            changes.append(dict(old=old,new=new,count=count))
        destination=ROOT/output
        assert not destination.exists()
        if destination.suffix=='.py': ast.parse(text)
        destination.write_bytes(text.encode())
        derivations.append(dict(source=source,source_sha256=digest(ROOT/source),output=output,
            output_sha256=digest(destination),changes=changes))

    for role in ('control','candidate'):
        base=ROOT/f'artifacts/diagnostics/wp1408-uniform-{role}-payload-v1'
        identity=load(base/'result.json')
        manifest=watch(base/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
        out=ROOT/f'artifacts/diagnostics/wp1409-static-{role}-payload-v1'
        assert not out.exists()
        rows=[]
        for line in manifest.read_text().splitlines():
            value,name=line.split('  ./',1)
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            source=watch(base/'stage'/name,value)
            target=out/'stage'/name
            target.parent.mkdir(parents=True,exist_ok=True)
            if name==startup_name:
                target.write_bytes(static)
            else:
                os.link(source,target)
                assert os.path.samefile(source,target)
            rows.append((digest(target),name))
        assert len(rows)==402
        output_manifest=out/'PAYLOAD-SHA256SUMS'
        output_manifest.write_bytes(''.join(f'{value}  ./{name}\n' for value,name in rows).encode())
        identity.update(work_package='WP-1409-STATIC-UNIFORMS',
            source_payload_manifest_sha256=digest(manifest),payload_manifest_sha256=digest(output_manifest),
            diagnostic_ai_toggle_requested=True,ai_disabled_runtime_verified=False,
            startup_sha256=startup_hash,source_startup_sha256='05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f',
            runtime_tested=False,distributable=False)
        (out/'result.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
        watch(out/'result.json')
        fixtures[role]=str(out)
        derive(f'scripts/run-uniform-{role}-frame-packed-rpcs3-wp1408.ps1',
            f'scripts/run-static-uniform-{role}-rpcs3-wp1409.ps1',[
                ('# WP1407: fixed host-timed inventory sequence;', '# WP1409: fixed actor fixture and host-timed inventory sequence;'),
                ('05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f',startup_hash),
                ('WP-1408-UNIFORM-RUNTIME','WP-1409-STATIC-UNIFORMS'),
                ('wp1408-uniform-runtime-result.json','wp1409-static-runtime-result.json')])
    extra="""    assert fixture['diagnostic_ai_toggle_requested'] and not fixture['distributable']
    startup = ROOT/'tests/fixtures/wp1409-static-actors-dagger.txt'
    assert hashlib.sha256(watch(startup)).hexdigest() == fixture['startup_sha256']
    assert watch(startup).startswith(b'ToggleAI\\n')
"""
    derive('tools/review_uniform_runtime_frame_packed_wp1408.py','tools/review_static_uniform_runtime_wp1409.py',[
        ('wp1408-uniform-runtime-result.json','wp1409-static-runtime-result.json'),
        ('wp1408-runtime-inputs-v1.json','wp1409-static-inputs-v1.json'),
        ("f'scripts/run-uniform-{role}-frame-packed-rpcs3-wp1408.ps1'","f'scripts/run-static-uniform-{role}-rpcs3-wp1409.ps1'"),
        ("    role = fixture['role']",extra+"    role = fixture['role']"),
        ("work_package='WP-1408'","work_package='WP-1409'"),('WP1408_CLOSED_REVIEW','WP1409_STATIC_REVIEW'),
        ('preview_captures=records(tty,',
         "ai_toggle_requested=True, ai_state_read_directly=False,\n        residency_updates=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE'),\n        residency_retirements=records(tty,'OPENMW_PS3_EXTERIOR_RESIDENCY_RETIRE'),\n        preview_captures=records(tty,")])
    derive('scripts/close-uniform-observation-wp1408.ps1','scripts/close-static-observation-wp1409.ps1',[
        ("work_package='WP-1408'","work_package='WP-1409'"),('WP1408_CLOSED','WP1409_STATIC_CLOSED')])
    watch(ROOT/'scripts/wp1407-timed-ui-pad-stereo.py')
    watch(ROOT/'tests/fixtures/wp1407-timed-menu-sequence-stereo.json')
    watch(__file__)
    report=ROOT/'reports/input/wp1409-static-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1409',derivations=derivations,fixtures=fixtures,
        native_rebuilt=False,startup_sha256=startup_hash,only_startup_changed=True,
        normal_gameplay_ai_unchanged=True,ai_disabled_runtime_verified=False),indent=2)+'\n').encode())
    watch(report)
    frozen=ROOT/'reports/input/wp1409-static-inputs-v1.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print('WP1409_STATIC_READY roles=2 unchanged_eboots=1 startup='+startup_hash)


if __name__=='__main__': main()
