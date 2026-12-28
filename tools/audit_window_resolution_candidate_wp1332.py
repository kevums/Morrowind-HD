#!/usr/bin/env python3
"""Verify the corrected window consumer, retained game units and restored source."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--finalize-log',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(p,h=None):
        p = Path(p).resolve(strict=True)
        actual = digest(p)
        if h is not None and actual != h: raise RuntimeError('Identity changed: '+str(p))
        checked[str(p)] = actual
        return p
    def read(p,h=None): return json.loads(check(p,h).read_bytes())
    native = read(args.native)
    assert native['work_package']=='WP-1332' and len(native['units'])==32
    assert all(native[k] for k in ('all_consumers_compiled','link_passed','inputs_unchanged','source_restored'))
    assert len(native['compiled_targets'])==1 and native['reused_baseline_units']==31
    assert not native['changed_inputs'] and native['engine_source_overlays_applied']
    baseline = read(native['baseline'],'be2b0974727f488aef095ba37dfcda7bd445c4f8d7fca459017bb92f965a380e')
    control = read(native['control'],'f80f15f98b9eb0bc4190ddadf625b4f231840791f7527b740c728b2b4e42abec')
    assert all(control[k] for k in ('passed','inputs_unchanged','source_restored')) and control['unit']['reproduced_exactly']
    check(control['unit']['control_object'],control['unit']['original_sha256'])
    check(control['unit']['control_object']+'.d',control['unit']['dependency_file_sha256'])
    assert compiled_dependencies(Path(control['unit']['control_object']))==set(control['unit']['dependency_paths'])
    for p,h in control['verified_inputs_sha256'].items(): check(p,h)
    source = read(native['source_identity'],native['source_identity_sha256'])
    for p,h in source['input_sha256'].items(): check(p,h)
    assert len(native['protected_original_sha256'])==40
    for p,h in native['protected_original_sha256'].items(): check(p,h)
    applied = {str(Path(source['source_root'])/n):dict(path=r['production'],sha256=r['production_sha256'])
               for n,r in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    for p,h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256']==h
            check(applied[p]['path'],h)
        else: check(p,h)
    old = {u['target']:u for u in baseline['units']}
    for u in native['units']:
        obj = Path(u['candidate_object'])
        check(obj,u['candidate_sha256'])
        check(str(obj)+'.d',u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(u['dependency_paths'])
        if u['target'] in old: assert u['candidate_sha256']==old[u['target']]['candidate_sha256']
        else:
            assert u['target']==control['unit']['target'] and u['original_sha256']==control['unit']['control_sha256']
            assert u['candidate_sha256']!=u['original_sha256']
    check(native['patch'],native['patch_sha256'])
    assert len(native['archives'])==3 and all(a['ordered_member_payloads_verified'] for a in native['archives'])
    assert sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives'])==2
    check(args.native.parent/'openmw-wp1332-v1-raw.elf',native['raw_sha256'])
    sums = check(args.native.parent/'SHA256SUMS')
    for line in sums.read_text().splitlines():
        h,p = line.split('  ',1)
        check(p,h)
    log = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in log and 'branches=0' in log
    imports = [json.loads(line) for line in log.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored = read(args.native.parent/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files'])==39
    report = dict(work_package='WP-1332',verification_passed=True,native_evidence=str(args.native.resolve()),
        original_engine_reproduced=True,rebuilt_native_units=1,reused_native_units=31,protected_originals_unchanged=40,
        linked_game_candidate=True,zero_inline_savres_branches=True,valid_import_count=585,
        runtime_acceptance=False,physical_ps3_evidence=False,hardware_package_promoted=False,
        files_rehashed=len(checked),checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1332_NATIVE_WINDOW_AUDIT_PASS files='+str(len(checked)))


if __name__=='__main__': main()
