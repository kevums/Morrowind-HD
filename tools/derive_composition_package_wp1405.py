"""Reuse the hardware update workflow for the audited WP1403 stereo candidate."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    rows = []
    seal_path = ROOT/'reports/input/wp1403-native-completion-seal-v1.json'
    assert digest(seal_path) == 'c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037'
    seal = json.loads(seal_path.read_bytes())
    assert seal['candidate_sealed'] and seal['native_session_closed'] and seal['linked']

    def derive(source, destination, edits):
        text = (ROOT/source).read_text()
        applied = []
        for old, new in edits:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            applied.append(dict(old=old, new=new, count=count))
        output = ROOT/destination
        assert not output.exists()
        output.write_bytes(text.encode())
        if output.suffix == '.py':
            ast.parse(text)
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=destination,
            output_sha256=digest(output), changes=applied))

    common = [
        ('wp1402-v2.49-cell-load-trace', 'wp1405-v2.50-stereo-composition'),
        ('wp1400-menu-focus-hardware-v1', 'wp1402-cell-load-trace-hardware-v1'),
        ('wp1402-cell-load-trace-hardware-v1', 'wp1405-stereo-composition-hardware-v1'),
        # Restore the base path after replacing the new stage identity.
        ("BASE = ROOT/'artifacts/diagnostics/wp1405-stereo-composition-hardware-v1'",
         "BASE = ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-hardware-v1'"),
    ]
    # Each file gets deliberate path edits; the executable remains WP1403.
    package_edits = common + [
        ('wp1402-cell-load-trace-isolated-nativepack-v1', 'wp1403-composition-order-isolated-nativepack-v1'),
        ('wp1402-cell-load-trace-nativepack-v1', 'wp1403-composition-order-nativepack-v1'),
        ('wp1402-cell-load-trace-native-audit-v1.json', 'wp1403-composition-order-native-audit-v1.json'),
        ('wp1402-cell-load-trace-isolation-v1.json', 'wp1403-composition-order-isolation-v1.json'),
        ('wp1402-completion-seal-v1.json', 'wp1403-native-completion-seal-v1.json'),
        ('openmw-wp1402-runtime-linked.elf', 'openmw-wp1403-runtime-linked.elf'),
        ('param-openmw-wp1402-cell-load-trace.xml', 'param-openmw-wp1405-stereo-composition.xml'),
        ('wp1402-cell-load-trace.enabled', 'wp1405-stereo-composition.enabled'),
        ('OPENMWPS3-W1402', 'OPENMWPS3-W1403'),
        ('WP1402 Cell Load Trace', 'WP1405 Stereo Composition'),
        ('WORK_PACKAGE=\'WP1402\'', 'WORK_PACKAGE=\'WP1405\''),
        ('WP1402_HARDWARE_STAGE_READY', 'WP1405_HARDWARE_STAGE_READY'),
        ('WP-1402-HARDWARE', 'WP-1405-HARDWARE'),
        ('02.49', '02.50'),
        ('f2e6d01ea011c224bda4a6a61df288ca74cf05e62049b00d2a7806e5edc1f09a', seal['isolated_eboot_sha256']),
        ('7b678db77afbec7a8d5153b8d785f6195561b80a45a72f1d963a0e15cbfc79be',
         '1539426fc763b42631e2b785fd3b0ef7060d3054dd6aa00d5396ab9616eca1d2'),
        ('f143e5b99a25076492ac1e79d00231260dc1eb4f01d813a43ee37229e0fbd9b1', seal['native_audit_sha256']),
        ('817290753b5a147cf0e459f4ca7dbc0c962618e30ce06d6ea5f82d2b9730ccbd', digest(seal_path)),
        ('74f7f0aefd4ef57dcefc50ea658c4a776aca1763ba526b999b3790dd192b3936', seal['native_identity_sha256']),
        ("audit['bounded_cell_load_diagnostics']", "audit['composition_patch_before_bind'] and audit['cell_load_diagnostics_retained']"),
        ('executable_unchanged_from_wp1402=True', 'executable_unchanged_from_wp1403=True'),
        ('diagnostic_only=True', 'diagnostic_only=False, experimental_candidate=True'),
        ('Bounded cell-load diagnostic; runtime validation pending',
         'Frame-packed and sequential saved-world smoke checks pass; physical freezes remain unverified'),
        ('WP1402 bounded cell-load trace and retained map/save fixes; hardware validation pending',
         'WP1405 composition constants before bind; retains WP1402 cell-load trace; hardware validation pending'),
        ('Deliver the existing WP1402 executable on explicit request; runtime remains incomplete.',
         'Package the WP1403 stereo candidate after closed WP1404 rendering checks.'),
    ]
    runtime_gate = '''    for mode, profile, attempt, revision in (('frame-packed', 2, '0002', 'v2'), ('sequential', 3, '0001', 'v1')):
        review_path = ROOT/f'reports/input/wp1404-{mode}-review-{revision}.json'
        review = read(review_path)
        visual = read(ROOT/f'reports/input/wp1404-{mode}-visual-v1.json')
        evidence = ROOT/f'reports/runtime/wp1404-composition-{mode}-{attempt}'
        closed = read(evidence/'host-closure.json')
        scoped = read(evidence/'wp1404-composition-smoke-result.json')
        assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed'] and not closed['rpcs3_running']
        assert review['closed_and_audited'] and review['smoke_checks_passed'] and all(review['checks'].values())
        assert review['display_profile'] == profile and len(review['images']) == 4
        assert scoped['eboot_sha256'] == EBOOT and scoped['passed']
        assert visual['review_sha256'] == digest(review_path) and visual['observed_after_runtime_closure']
        assert len(visual['images']) == 4 and all(row['visually_inspected'] for row in visual['images'])
        for image in review['images']:
            png = (evidence/image['ppm']).with_suffix('.verified.png')
            assert digest(png) == image['png_sha256']
            assert any(row['sha256'] == image['png_sha256'] for row in visual['images'])
            checked[png.relative_to(ROOT).as_posix()] = digest(png)
    assert seal['composition_patch_before_bind'] and seal['cell_load_diagnostics_retained']
'''
    package_edits += [
        ('    assert digest(BASE/\'PAYLOAD-SHA256SUMS\') == BASE_MANIFEST',
         runtime_gate+'    assert digest(BASE/\'PAYLOAD-SHA256SUMS\') == BASE_MANIFEST'),
        ('runtime_acceptance_passed=False, runtime_disposition=',
         'runtime_acceptance_passed=False, stereo_saved_world_smoke_passed=True, runtime_disposition='),
    ]
    derive('tools/package_cell_load_trace_hardware_wp1402.py',
           'tools/package_composition_hardware_wp1405.py', package_edits)

    audit_edits = [
        ('wp1402-v2.49-cell-load-trace', 'wp1405-v2.50-stereo-composition'),
        ('wp1402-cell-load-trace-hardware-v1', 'wp1405-stereo-composition-hardware-v1'),
        ('wp1400-menu-focus-hardware-v1', 'wp1402-cell-load-trace-hardware-v1'),
        ('wp1402-cell-load-trace-isolated-nativepack-v1', 'wp1403-composition-order-isolated-nativepack-v1'),
        ('wp1402-hardware-package', 'wp1405-hardware-package'),
        ('package_cell_load_trace_hardware_wp1402.py', 'package_composition_hardware_wp1405.py'),
        ('param-openmw-wp1402-cell-load-trace.xml', 'param-openmw-wp1405-stereo-composition.xml'),
        ('wp1402-cell-load-trace.enabled', 'wp1405-stereo-composition.enabled'),
        ('wp1400-menu-focus.enabled', 'wp1402-cell-load-trace.enabled'),
        ('OPENMWPS3-W1402', 'OPENMWPS3-W1403'),
        ('WP1402 Cell Load Trace', 'WP1405 Stereo Composition'),
        ('WP-1402-HARDWARE', 'WP-1405-HARDWARE'),
        ('02.49', '02.50'),
        ('f2e6d01ea011c224bda4a6a61df288ca74cf05e62049b00d2a7806e5edc1f09a', seal['isolated_eboot_sha256']),
        ('7b678db77afbec7a8d5153b8d785f6195561b80a45a72f1d963a0e15cbfc79be',
         '1539426fc763b42631e2b785fd3b0ef7060d3054dd6aa00d5396ab9616eca1d2'),
        ('executable_unchanged_from_wp1402=True', 'executable_unchanged_from_wp1403=True'),
        ('diagnostic_only=True', 'diagnostic_only=False, experimental_candidate=True'),
        ('Audit the requested WP1402 update without claiming runtime acceptance.',
         'Audit the WP1405 update without promoting emulator checks to hardware acceptance.'),
        ("    assert identity['fresh_profile'] == 'OPENMWPS3-W1403'",
         "    assert identity['fresh_profile'] == 'OPENMWPS3-W1403'\n    assert identity['stereo_saved_world_smoke_passed']"),
        ('owner_content_included=False, save_fixture_included=False, runtime_acceptance_passed=False,',
         'owner_content_included=False, save_fixture_included=False, runtime_acceptance_passed=False,\n        stereo_saved_world_smoke_passed=True,'),
    ]
    derive('tools/audit_cell_load_trace_hardware_wp1402.py',
           'tools/audit_composition_hardware_wp1405.py', audit_edits)
    derive('config/param-openmw-wp1402-cell-load-trace.xml',
           'config/param-openmw-wp1405-stereo-composition.xml', [
               ('02.49', '02.50'), ('WP1402 Cell Load Trace', 'WP1405 Stereo Composition')])
    output = ROOT/'reports/input/wp1405-package-tool-derivation-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1405', derivations=rows,
        native_seal_sha256=digest(seal_path), packaging_executed=False), indent=2)+'\n').encode())
    print('WP1405_PACKAGE_TOOLS_PREPARED files=3 runtime_gate_required=1 packaging_executed=0')


if __name__ == '__main__':
    main()
