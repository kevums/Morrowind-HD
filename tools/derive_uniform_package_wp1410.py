"""Retain the existing hardware update workflow for the tested WP1408 renderer."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    runtime_path=ROOT/'reports/input/wp1409-completion-v1.json'
    runtime=json.loads(runtime_path.read_bytes())
    assert runtime['weapon_paths_verified'] and runtime['static_observations_verified'] and runtime['all_sessions_closed']
    seal_path=ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json'
    seal=json.loads(seal_path.read_bytes())
    assert seal['isolated_eboot_sha256'] == runtime['candidate_eboot_sha256']
    audit_path=ROOT/'reports/renderer/wp1408-leaf-uniform-batch-native-audit-v1.json'
    audit=json.loads(audit_path.read_bytes())
    base_manifest=ROOT/'artifacts/diagnostics/wp1405-stereo-composition-hardware-v1/PAYLOAD-SHA256SUMS'
    rows=[]
    outputs=[]

    def derive(source,output,edits):
        text=(ROOT/source).read_text()
        changes=[]
        for old,new in edits:
            count=text.count(old)
            assert count,(source,old)
            text=text.replace(old,new)
            changes.append(dict(old=old,new=new,count=count))
        dest=ROOT/output
        assert not dest.exists()
        if dest.suffix=='.py': ast.parse(text)
        data=text.encode()
        outputs.append((dest,data))
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=output,
            output_sha256=hashlib.sha256(data).hexdigest(),changes=changes))

    common=[
        ('wp1405-v2.50-stereo-composition','wp1410-v2.51-renderer-update'),
        ('wp1405-stereo-composition-hardware-v1','wp1410-renderer-update-hardware-v1'),
        ('wp1402-cell-load-trace-hardware-v1','wp1405-stereo-composition-hardware-v1'),
        ('wp1403-composition-order-isolated-nativepack-v1','wp1408-leaf-uniform-batch-isolated-nativepack-v1'),
        ('036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66',runtime['candidate_eboot_sha256']),
        ('1539426fc763b42631e2b785fd3b0ef7060d3054dd6aa00d5396ab9616eca1d2',digest(base_manifest)),
        ('param-openmw-wp1405-stereo-composition.xml','param-openmw-wp1410-renderer-update.xml'),
        ('wp1405-stereo-composition.enabled','wp1410-renderer-update.enabled'),
        ('OPENMWPS3-W1403','OPENMWPS3-W1408'),('WP1405 Stereo Composition','WP1410 Renderer Update'),
        ('WP-1405-HARDWARE','WP-1410-HARDWARE'),('02.50','02.51'),
        ('stereo_saved_world_smoke_passed','mono_frame_packed_rendering_passed'),
        ('physical_ps3_tested=False,','physical_ps3_tested=False, sequential_candidate_retested=False,'),
        ('executable_unchanged_from_wp1403=True','executable_unchanged_from_wp1408=True')]
    text=(ROOT/'tools/package_composition_hardware_wp1405.py').read_text()
    old_gate=text[text.index('    for mode, profile, attempt, revision in '):text.index("    assert digest(BASE/'PAYLOAD-SHA256SUMS')")]
    gate=f"""    runtime = read(ROOT/'reports/input/wp1409-completion-v1.json', '{digest(runtime_path)}')
    assert runtime['weapon_paths_verified'] and runtime['static_observations_verified'] and runtime['all_sessions_closed']
    assert runtime['candidate_eboot_sha256'] == EBOOT and not runtime['hardware_fps_verified']
    sealed = {{path.replace(chr(92), '/').split('/openmw-ps3/', 1)[1]: expected
              for path, expected in runtime['checked_files_sha256'].items()}}
    def sealed_read(path):
        return read(path, sealed[path.relative_to(ROOT).as_posix()])
    for mode, profile in (('mono', 0), ('frame-packed', 2)):
        for prefix in ('weapon', 'static-candidate'):
            review = sealed_read(ROOT/f'reports/input/wp1409-{{prefix}}-{{mode}}-review-v1.json')
            assert review['scoped_checks_passed'] and review['closed_and_audited']
            assert review['eboot_sha256'] == EBOOT and review['display_profile'] == profile
            assert len(review['images']) == 5
            evidence = ROOT/f'reports/runtime/wp1409-{{prefix}}-{{mode}}-0001'
            closed = sealed_read(evidence/'host-closure.json')
            assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed'] and not closed['rpcs3_running']
            if prefix == 'weapon': assert review['checks']['drawn_first_person_extraction']
    visual = sealed_read(ROOT/'reports/input/wp1409-visual-review-v1.json')
    assert visual['inspected_only_after_closure'] and visual['both_weapon_modes_verified']
    for path, expected in visual['checked_files_sha256'].items():
        relative = path.replace(chr(92), '/').split('/openmw-ps3/', 1)[1]
        assert digest(ROOT/relative) == expected
        checked[relative] = expected
"""
    # Replace the old runtime gate first, while its original source text is exact.
    derive('tools/package_composition_hardware_wp1405.py','tools/package_uniform_hardware_wp1410.py',[
        (old_gate,gate),*common,
        ('Package the WP1403 stereo candidate after closed WP1404 rendering checks.',
         'Package the WP1408 renderer after closed ordinary, first-person and fixed-actor checks.'),
        ('wp1403-native-completion-seal-v1.json','wp1408-linked-runtime-completion-v1.json'),
        ('wp1403-composition-order-native-audit-v1.json','wp1408-leaf-uniform-batch-native-audit-v1.json'),
        ('wp1403-composition-order-nativepack-v1','wp1408-leaf-uniform-batch-nativepack-v1'),
        ('wp1403-composition-order-isolation-v1.json','wp1408-leaf-uniform-isolation-v1.json'),
        ('openmw-wp1403-runtime-linked.elf','openmw-wp1408-runtime-linked.elf'),
        ('7aa14ddf412e6c075e176406345bcb5b7abeeb78f6e19f74972066c3a131e862',digest(audit_path)),
        ('c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037',digest(seal_path)),
        ('96bfe8e4530272f7d34af4f8d421d71e1bf3a072cd16302e4a2748ca9aeed4dc',audit['native_identity_sha256']),
        ("seal['candidate_sealed'] and seal['native_session_closed'] and not seal['runtime_tested']",
         "seal['linked_candidate_sealed'] and seal['bounded_observations_verified']"),
        ("audit['composition_patch_before_bind']","audit['retained_composition_order']"),
        ('WP1405 composition constants before bind; retains WP1402 cell-load trace; hardware validation pending',
         'WP1410 renderer update: UI program reuse and per-leaf uniform selection; hardware validation pending'),
        ('Frame-packed and sequential saved-world smoke checks pass; physical freezes remain unverified',
         'Mono/frame-packed world, inventory and drawn weapons checked; physical freezes and FPS unverified'),
        ("WORK_PACKAGE='WP1405'","WORK_PACKAGE='WP1410'"),('WP1405_HARDWARE_STAGE_READY','WP1410_HARDWARE_STAGE_READY'),
        ('controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,',
         "controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,\n        native_build_baseline='WP1406', delivery_baseline='WP1405',")])
    derive('tools/audit_composition_hardware_wp1405.py','tools/audit_uniform_hardware_wp1410.py',[
        *common,
        ('Audit the WP1405 update without promoting emulator checks to hardware acceptance.',
         'Audit the WP1410 update without promoting emulator checks to hardware acceptance.'),
        ('wp1405-hardware-package','wp1410-hardware-package'),
        ('package_composition_hardware_wp1405.py','package_uniform_hardware_wp1410.py'),
        ('wp1402-cell-load-trace.enabled','wp1405-stereo-composition.enabled')])
    derive('config/param-openmw-wp1405-stereo-composition.xml','config/param-openmw-wp1410-renderer-update.xml',[
        ('02.50','02.51'),('WP1405 Stereo Composition','WP1410 Renderer Update')])
    output=ROOT/'reports/input/wp1410-package-derivation-v1.json'
    assert not output.exists()
    for path,data in outputs: path.write_bytes(data)
    output.write_bytes((json.dumps(dict(work_package='WP-1410',runtime_seal_sha256=digest(runtime_path),
        derivations=rows,packaging_executed=False),indent=2)+'\n').encode())
    print('WP1410_PACKAGE_TOOLS_READY files=3')


if __name__=='__main__': main()
