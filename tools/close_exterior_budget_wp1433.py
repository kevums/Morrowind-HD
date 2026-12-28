"""Close the bounded door/movement test and describe its remaining limits."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    evidence = ROOT/'reports/runtime/wp1433-exterior-budget-0001'
    runtime = json.loads((evidence/'wp1433-exterior-budget-result.json').read_bytes())
    assert runtime['passed'] and all(runtime['checks'].values())
    assert json.loads((evidence/'post-run-payload-audit.json').read_bytes())['selected_rpcs3_stopped']
    package_audit = ROOT/'reports/input/wp1433-hardware-package.json'
    package = json.loads(package_audit.read_bytes())
    assert package['raw_package_verified'] and package['finalized_header_verified']
    assert runtime['eboot_sha256'] == package['eboot_sha256']
    tty = (evidence/'TTY.log').read_text(errors='replace')
    assert 'failed to render' not in tty
    phases = []; current = None
    for line in tty.splitlines():
        if 'Unloading cell Seyda Neen, Census and Excise Office' in line:
            current = []; phases.append(current)
        elif 'Loading cell Seyda Neen, Census and Excise Office' in line:
            current = None
        if current is not None and line.startswith('OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE '):
            current.append(dict(re.findall(r'(\w+)=([^\s]+)', line)))
    assert len(phases) == 2 and all(phases)
    visits = []
    for rows in phases:
        activations = [r for r in rows if int(r['activated']) > 0]
        moved = [r for r in activations if abs(float(r['player_x']) + 10198.942) > 256
            or abs(float(r['player_y']) + 71534.180) > 256]
        visits.append(dict(activated=sum(int(r['activated']) for r in activations),
            peak_residents=max(int(r['residents']) for r in rows),
            movement_activated=sum(int(r['activated']) for r in moved),
            last=rows[-1]))
    assert all(v['activated'] > 80 and v['peak_residents'] > 90 for v in visits)
    assert visits[-1]['movement_activated'] >= 3
    assert 'event=activate id=ex_nord_house_03 distance=732.966' in tty
    assert 'event=retire' in tty
    summary = json.loads((evidence/'exterior-transition-summary.json').read_bytes())
    timings = [g['first_activation_seconds'] for g in summary['generations'][1:]]
    assert len(timings) == 2 and all(t is not None and 0 < t < 1 for t in timings)
    visual_files = ['08-first-return.png', '13-office-return.png', '16-second-interior.png',
        '18-second-return.png', '19-town-route.png', '20-moving-town.png', '21-onward.png',
        '22-route.png', '23-lane.png']
    files = [evidence/name for name in visual_files]
    files += [evidence/name for name in ('TTY.log', 'post-run-payload-audit.json',
        'wp1433-exterior-budget-result.json', 'exterior-transition-summary.json',
        'openmw_ps3_w1433_exterior_transition.txt',
        'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt',
        'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm')]
    report = dict(work_package='WP-1433-RUNTIME', passed=True,
        scope='Near scenery resumes after two office exits and continues activating after local movement',
        eboot_sha256=runtime['eboot_sha256'], repeated_actual_door_exits=2,
        ordinary_owner_save_load=True, movement_reactivation_verified=True,
        retired_objects_replaced=True, visits=visits, first_activation_seconds=timings,
        post_run_restoration_verified=True, physical_ps3_evidence=False,
        full_scenery_coverage_verified=False, distant_cell_boundary_traversal_tested=False,
        visible_pop_in_remains=True, pressure_loading_batch=1,
        pending_objects_and_memory_blocks_remain=True, hardware_fps_verified=False,
        current_stereo_retested=False, new_game_retested=False,
        checked_files_sha256={str(p.relative_to(ROOT)):digest(p) for p in files})
    assessment = ROOT/'reports/renderer/wp1433-exterior-runtime-assessment-v1.json'
    assert not assessment.exists()
    assessment.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    folder = ROOT/'artifacts/updates/wp1433-v2.63-exterior-heap'
    final = folder/'openmw-ps3-wp1433-v2.63-exterior-heap-update.gnpdrm.pkg'
    assert digest(final) == package['final_package_sha256']
    readme = folder/'HARDWARE-TEST.txt'; assert not readme.exists()
    readme.write_bytes(('WP1433 v2.63 - exterior streaming hardware candidate\n\n'
        'Install this .gnpdrm.pkg over your existing OMWP00010 installation.\n'
        'Use 720p 2D. Load the door-facing kevy save, enter the unlocked\n'
        'Census and Excise Office, then leave. Repeat and walk through town.\n'
        'This package contains no saves or replacement ESM/BSA game archives.\n\n'
        'RPCS3: exact package executable tested with two real office exits;\n'
        'nearby buildings and trees returned, and further objects activated\n'
        'after movement. Pop-in and memory-limited pending objects remain.\n'
        'This does not establish complete scenery coverage, long-distance\n'
        'cell streaming, hardware performance, or 3D compatibility.\n\n'
        'If it fails, collect before relaunching:\n'
        '/dev_hdd0/tmp/openmw_ps3_w1433_exterior_transition.txt\n'
        '/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt\n'
        'openmw-wp1159.log from the same run\n\n'
        'SHA256 '+digest(final)+'\n').encode())
    closure = dict(work_package='WP-1433-DELIVERY', version='02.63',
        final_package=str(final), final_package_sha256=digest(final), final_package_bytes=final.stat().st_size,
        package_audit_sha256=digest(package_audit), runtime_assessment_sha256=digest(assessment),
        readme_sha256=digest(readme), runtime_tested=True, physical_ps3_tested=False,
        full_goal_complete=False, visible_pop_in_remains=True)
    out = ROOT/'reports/input/wp1433-delivery-closure-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(closure, indent=2)+'\n').encode())
    print(json.dumps(dict(visits=visits, first_activation_seconds=timings, **closure), indent=2))

if __name__ == '__main__': main()
