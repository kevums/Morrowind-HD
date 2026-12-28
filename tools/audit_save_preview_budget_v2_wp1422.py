"""Independently verify bounded-preview host evidence and native consumer closure."""
import json
from pathlib import Path
import subprocess
from prepare_save_preview_budget_v3_wp1422 import ROOT, BASE, BASE_SHA, OUT as SOURCE, HELPER, digest
from compile_save_preview_budget_v2_wp1422 import OUT as OBJECTS, HOST


def main():
    checked = {}
    def watch(p, expected=None):
        p = Path(p).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h; return p
    def read(p, expected=None): return json.loads(watch(p, expected).read_bytes())
    base = read(BASE, BASE_SHA)
    source = read(SOURCE/'source-manifest.json')
    host = read(HOST)
    edges = read(ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-edges-v3/result.json')
    assert host['host_tests_passed'] and host['asan_ubsan'] and edges['passed']
    assert edges['control_rejects_observed_memory'] and edges['candidate_publishes_at_observed_memory']
    for report in (host, edges):
        for p, h in report['checked_files_sha256'].items(): watch(p, h)
    compiled_path = OBJECTS/'compiler-result.json'; compiled = read(compiled_path)
    assert compiled['source_manifest_sha256'] == digest(SOURCE/'source-manifest.json')
    assert compiled['host_result_sha256'] == digest(HOST)
    assert all(compiled[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'source_restored', 'inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for key in ('watched_input_sha256', 'protected_original_sha256'):
        for p, h in compiled[key].items(): watch(p, h)
    before = {u['target']: u for u in base['units']}; after = {u['target']: u for u in compiled['units']}
    assert before.keys() == after.keys() and len(after) == 52
    target, = compiled['objects']
    assert target.endswith('/mwgui/savegamedialog.cpp.obj')
    assert all(after[k] == before[k] for k in before if k != target)
    objects = compiled['objects'][target]
    for role in ('control', 'candidate'):
        row = objects[role]; watch(row['object'], row['sha256']); watch(row['object']+'.d', row['dependency_file_sha256'])
    assert objects['control']['sha256'] == before[target]['candidate_sha256']
    assert objects['candidate']['sha256'] == after[target]['candidate_sha256'] != objects['control']['sha256']
    old, new = (objects[role]['dependency_sha256'] for role in ('control', 'candidate'))
    assert set(new)-set(old) == {str(ROOT/HELPER)} and not set(old)-set(new)
    changed = {p for p in old if new[p] != old[p]}
    assert changed == {r['destination'] for r in source['files'] if r['relative'] != HELPER}
    for row in source['files']:
        watch(row['candidate'], row['candidate_sha256'])
        assert new[row['destination']] == row['candidate_sha256']
    for row in after.values(): watch(row['candidate_object'], row['candidate_sha256'])
    size = watch(Path(objects['candidate']['compile_command'][0]).with_name('ppu-size'))
    sizes = subprocess.check_output([str(size), objects['control']['object'], objects['candidate']['object']], text=True)
    oldsize, newsize = [list(map(int, line.split()[:3])) for line in sizes.splitlines()[1:]]
    assert newsize[2] == oldsize[2], 'Scratch must not become resident static storage'
    watch(__file__)
    result = dict(work_package='WP-1422', native_object_verification_passed=True,
        original_control_reproduced_exactly=True, compiler_result=str(compiled_path), compiler_result_sha256=digest(compiled_path),
        rebuilt_objects=1, retained_objects=51, changed_dependencies=sorted(changed), added_dependencies=[str(ROOT/HELPER)],
        source_restored=True, inputs_unchanged=True, size_output=sizes, size_control=oldsize, size_candidate=newsize,
        reserve_bytes=8388608, decode_admission_bytes=327680, observed_margin_after_admission=40960,
        native_runtime_tested=False, hardware_freeze_resolved=False, checked_files_sha256=checked)
    out = ROOT/'reports/renderer/wp1422-save-preview-budget-object-audit-v2.json'
    assert not out.exists(); out.write_text(json.dumps(result, indent=2)+'\n')
    print('WP1422_OBJECT_AUDIT_PASS rebuilt=1 retained=51 reserve_unchanged=1')


if __name__ == '__main__': main()
