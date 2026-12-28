"""Seal the linked candidate and bounded observations, keeping performance/hardware limits explicit."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def local(path):
        return Path(str(path).replace('/mnt/f/DEV/OpenMW PS3/openmw-ps3/', str(ROOT)+'/')).resolve(strict=True)

    def watch(path, expected=None):
        path = local(path)
        value = checked.get(str(path))
        if value is None:
            value = hashlib.sha256(path.read_bytes()).hexdigest()
            checked[str(path)] = value
        assert expected is None or value == expected, str(path)
        return path

    def digest(path): return checked[str(watch(path))]
    def load(path): return json.loads(watch(path).read_bytes())

    checkpoint = load(ROOT/'reports/input/wp1408-checkpoint-v1.json')
    assert checkpoint['compiled_checkpoint_verified']
    for path, value in checkpoint['checked_files_sha256'].items(): watch(path, value)
    audit_path = ROOT/'reports/renderer/wp1408-leaf-uniform-batch-native-audit-v1.json'
    audit = load(audit_path)
    assert audit['verification_passed'] and (audit['rebuilt_game_objects'],audit['retained_game_objects']) == (1,44)
    native = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-nativepack-v1'
    identity = load(native/'candidate-identity.json')
    assert digest(native/'candidate-identity.json') == audit['native_identity_sha256']
    assert identity['link_passed'] and identity['source_restored'] and identity['inputs_unchanged']
    for line in watch(native/'SHA256SUMS').read_text().splitlines():
        value, path = line.split('  ',1); watch(path,value)
    isolated = ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-isolated-nativepack-v1'
    boot = load(isolated/'boot-isolation.json')
    isolation = load(ROOT/'reports/renderer/wp1408-leaf-uniform-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert boot['native_audit_sha256'] == digest(audit_path)
    assert boot['native_identity_sha256'] == audit['native_identity_sha256']
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        value, path = line.split('  ',1); watch(path,value)
    eboot = digest(isolated/'EBOOT.BIN')
    frozen = load(ROOT/'reports/input/wp1408-runtime-inputs-v1.json')
    for path,value in frozen.items(): watch(path,value)
    reviews, comparisons = {}, {}
    for mode in ('mono','frame-packed'):
        for role in ('control','candidate'):
            review = load(ROOT/f'reports/input/wp1408-{role}-{mode}-review-v1.json')
            assert review['closed_and_audited'] and review['scoped_checks_passed']
            assert len(review['checks']) == 53 and not review['failed_checks']
            assert not review['generic_session_gate_passed'] and not review['hardware_freeze_resolved']
            assert len(review['images']) == 5
            if role == 'candidate': assert review['eboot_sha256'] == eboot
            for path,value in review['checked_files_sha256'].items(): watch(path,value)
            reviews[role+'-'+mode] = dict(evidence=review['evidence'], samples={
                name:group['samples'] for name,group in review['groups'].items()})
        comparison = load(ROOT/f'reports/renderer/wp1408-{mode}-comparison-v1.json')
        assert comparison['matched_fixture_and_schedule']
        assert comparison['normalized_payload_differences'] == ['USRDIR/EBOOT.BIN']
        for path,value in comparison['checked_files_sha256'].items(): watch(path,value)
        comparisons[mode] = dict(workloads_match={name:group['workload_shapes_match']
            for name,group in comparison['groups'].items()}, first_person_extraction=comparison['first_person_extraction'])
    visual = load(ROOT/'reports/input/wp1408-visual-review-v1.json')
    assert visual['inspected_only_after_closure'] and len(visual['runs']) == 4
    assert all(r['inventory_preview_visible'] and r['world_hud_recovery_visible'] for r in visual['runs'])
    for path,value in visual['checked_files_sha256'].items(): watch(path,value)
    closure = load(ROOT/'reports/input/wp1408-linked-runtime-closure-v1.json')
    assert closure['all_sessions_terminal'] and closure['owned_processes_stopped'] and closure['shared_lease_available']
    assert closure['lock_retained']
    for name in ('link','isolation','runtime'):
        derivation = load(ROOT/f'reports/input/wp1408-{name}-tool-derivation-v1.json')
        for row in derivation['derivations']:
            source=watch(ROOT/row['source'],row['source_sha256'])
            output=watch(ROOT/row['output'],row['output_sha256'])
            text=source.read_text()
            for change in row['changes']:
                assert text.count(change['old'])==change['count']
                text=text.replace(change['old'],change['new'])
            assert text.encode()==output.read_bytes()
    for directory,pattern in (('tools','*wp1408*'),('scripts','*wp1408*'),
        ('reports/input','wp1408*'),('reports/renderer','wp1408*')):
        for path in (ROOT/directory).glob(pattern):
            if path.is_file(): watch(path)
    for directory in (native,isolated):
        for path in directory.iterdir():
            if path.is_file(): watch(path)
    watch(ROOT/'docs/wp1408-linked-uniform-runtime.md')
    out=ROOT/'reports/input/wp1408-linked-runtime-completion-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1408', linked_candidate_sealed=True,
        native_identity_sha256=audit['native_identity_sha256'], isolated_eboot_sha256=eboot,
        bounded_observations_verified=True, observations=reviews, comparisons=comparisons,
        generic_session_completion_verified=False, first_person_weapon_verified=False,
        controlled_overall_speedup_verified=False, hardware_fps_verified=False,
        hardware_freeze_resolved=False, hardware_package_created=False, production_baseline_promoted=False,
        full_port_goal_complete=False, checked_files_sha256=checked),indent=2)+'\n').encode())
    print('WP1408_LINKED_RUNTIME_SEALED files='+str(len(checked))+' observations=4 hardware=0')


if __name__=='__main__': main()
