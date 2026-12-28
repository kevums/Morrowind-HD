"""Derive an install-over-existing hardware test package from closed WP1413 evidence."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    seal_path=ROOT/'reports/input/wp1413-completion-v1.json'
    seal=json.loads(seal_path.read_bytes())
    assert seal['all_owned_sessions_closed'] and seal['native_audit_passed']
    assert seal['first_interior_and_name_prompt_visually_verified']
    assert not seal['strict_comparison_passed'] and not seal['controlled_speedup_established']
    audit_path=ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json'
    audit=json.loads(audit_path.read_bytes())
    base_manifest=ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1/PAYLOAD-SHA256SUMS'
    rows=[]; outputs=[]

    def derive(source,output,edits):
        text=(ROOT/source).read_bytes().decode().replace('\r\n','\n');changes=[]
        for old,new in edits:
            count=text.count(old);assert count,(source,old)
            text=text.replace(old,new);changes.append(dict(old=old,new=new,count=count))
        dest=ROOT/output;assert not dest.exists()
        if dest.suffix=='.py':ast.parse(text)
        data=text.encode();outputs.append((dest,data))
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=output,
            output_sha256=hashlib.sha256(data).hexdigest(),changes=changes))

    common=[
        ('wp1410-v2.51-renderer-update','wp1414-v2.52-new-game-cache'),
        ('wp1410-renderer-update-hardware-v1','wp1414-new-game-cache-hardware-v1'),
        ('wp1405-stereo-composition-hardware-v1','wp1410-renderer-update-hardware-v1'),
        ('wp1408-leaf-uniform-batch-isolated-nativepack-v1','wp1413-startup-ref-cache-isolated-nativepack-v1'),
        ('06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee',seal['eboot_sha256']),
        ('f9a32a623dd266d3425a932168b550cd583b30f4ceb4c399c5fa2a99fa893f4c',digest(base_manifest)),
        ('param-openmw-wp1410-renderer-update.xml','param-openmw-wp1414-new-game-cache.xml'),
        ('wp1410-renderer-update.enabled','wp1414-new-game-cache.enabled'),
        ('WP1410 Renderer Update','WP1414 New Game Cache'),('WP-1410-HARDWARE','WP-1414-HARDWARE'),
        ('02.51','02.52'),('mono_frame_packed_rendering_passed','ordinary_new_game_passed'),
        ('executable_unchanged_from_wp1408','executable_unchanged_from_wp1413')]
    source=(ROOT/'tools/package_uniform_hardware_wp1410.py').read_bytes().decode().replace('\r\n','\n')
    old_gate=source[source.index("    seal = read(ROOT/"):source.index("    assert digest(BASE/'PAYLOAD-SHA256SUMS')")]
    gate=f"""    seal = read(ROOT/'reports/input/wp1413-completion-v1.json', SEAL_SHA)
    audit = read(ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json', AUDIT_SHA)
    native = read(ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-nativepack-v1/candidate-identity.json', NATIVE_SHA)
    boot = read(ISOLATED/'boot-isolation.json')
    assert seal['all_owned_sessions_closed'] and seal['native_audit_passed']
    assert seal['first_interior_and_name_prompt_visually_verified'] and seal['scoped_runtime_checks']==62
    assert not seal['strict_comparison_passed'] and not seal['controlled_speedup_established']
    assert audit['verification_passed'] and audit['shared_reference_cache_verified'] and audit['cell_load_diagnostics_retained']
    assert audit['source_restored'] and audit['png_error_copy_bound_fixed']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(3,45)
    assert seal['native_identity_sha256']==audit['native_identity_sha256']==boot['native_identity_sha256']==NATIVE_SHA
    assert boot['native_audit_sha256']==AUDIT_SHA and boot['fresh_profile']=='OPENMWPS3-W1413'
    assert digest(ISOLATED/'openmw-wp1413-runtime-linked.elf')==boot['linked_sha256']
    assert digest(ISOLATED/'EBOOT.BIN')==seal['eboot_sha256']==EBOOT
    # Recheck every repository payload frozen by the closed observation. External
    # source/owner files are not package payloads; their prior native/runtime audits
    # remain bound by the sealed report hashes.
    sealed={{}}
    for path,expected in seal['checked_files_sha256'].items():
        normalized=path.replace(chr(92),'/')
        prefix='F:/DEV/OpenMW PS3/openmw-ps3/'
        if normalized.startswith(prefix):
            relative=normalized[len(prefix):]
            assert '..' not in Path(relative).parts
            assert digest(ROOT/relative)==expected,relative
            checked[relative]=expected;sealed[relative]=expected
    def sealed_read(relative):return read(ROOT/relative,sealed[relative])
    loader=sealed_read('reports/input/wp1413-loader-mono-review-v1.json')
    observation=sealed_read('reports/input/wp1413-cache-observation-v1.json')
    visual=sealed_read('reports/input/wp1413-visual-review-v1.json')
    closure=sealed_read('reports/runtime/wp1413-startup-ref-cache-mono-0001/host-closure.json')
    assert loader['scoped_checks_passed'] and len(loader['checks'])==62 and loader['eboot_sha256']==EBOOT
    assert observation['cache_accounting_passed'] and not observation['strict_comparison_passed']
    assert observation['native_eboot_sha256']==EBOOT and not observation['hardware_freeze_resolved']
    assert visual['first_interior_and_name_prompt_visually_verified'] and visual['inspected_after_runtime_closure']
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
"""
    derive('tools/package_uniform_hardware_wp1410.py','tools/package_cache_hardware_wp1414.py',[
        (old_gate,gate),*common,
        ('Package the WP1408 renderer after closed ordinary, first-person and fixed-actor checks.',
         'Package the WP1413 cache as a hardware test after closed ordinary New Game checks.'),
        ('181e2e23763dacb49d9c22ea67e9fa54f70cb7f09220780771e4be13d0f44f19',digest(seal_path)),
        ('3ecdae5282f69b8a9ff8871e1753ce6f78577c8ea13676f8d59578cd91551c82',digest(audit_path)),
        ('e29a0b7eeff54b8c3779d13471ffe8636ce3f58cca511f02ed60409bc4f61c22',audit['native_identity_sha256']),
        ('WP1410 renderer update: UI program reuse and per-leaf uniform selection; hardware validation pending',
         'WP1414 New Game reference cache; physical freeze and performance validation pending'),
        ('controlled_game_objects=45, rebuilt_game_objects=1, retained_game_objects=44,',
         'controlled_game_objects=48, rebuilt_game_objects=3, retained_game_objects=45,'),
        ("native_build_baseline='WP1406', delivery_baseline='WP1405',",
         "native_build_baseline='WP1412', delivery_baseline='WP1410',"),
        ('Mono/frame-packed world, inventory and drawn weapons checked; physical freezes and FPS unverified',
         'Ordinary mono New Game reached name prompt; strict timing comparison rejected; physical freeze and FPS unverified'),
        ('diagnostic_only=False,','diagnostic_only=True, controlled_speedup_established=False, current_stereo_retested=False,'),
        ("WORK_PACKAGE='WP1410'","WORK_PACKAGE='WP1414'"),('WP1410_HARDWARE_STAGE_READY','WP1414_HARDWARE_STAGE_READY')])
    derive('tools/audit_uniform_hardware_wp1410.py','tools/audit_cache_hardware_wp1414.py',[
        *common,('Audit the WP1410 update','Audit the WP1414 update'),
        ('OPENMWPS3-W1408','OPENMWPS3-W1413'),
        ('wp1410-hardware-package','wp1414-hardware-package'),
        ('package_uniform_hardware_wp1410.py','package_cache_hardware_wp1414.py'),
        ('wp1405-stereo-composition.enabled','wp1410-renderer-update.enabled'),
        ('diagnostic_only=False,','diagnostic_only=True, controlled_speedup_established=False, current_stereo_retested=False,')])
    derive('config/param-openmw-wp1410-renderer-update.xml','config/param-openmw-wp1414-new-game-cache.xml',[
        ('02.51','02.52'),('WP1410 Renderer Update','WP1414 New Game Cache'),
        ('Private owner-content renderer diagnostic; no game-data files.',
         'Private owner-content New Game diagnostic; no game-data files.')])
    report=ROOT/'reports/input/wp1414-package-derivation-v1.json';assert not report.exists()
    for path,data in outputs:path.write_bytes(data)
    report.write_bytes((json.dumps(dict(work_package='WP-1414',runtime_seal_sha256=digest(seal_path),
        strict_comparison_passed=False,derivations=rows,packaging_executed=False),indent=2)+'\n').encode())
    print('WP1414_PACKAGE_TOOLS_READY files=3 strict_comparison=0')


if __name__=='__main__':main()
