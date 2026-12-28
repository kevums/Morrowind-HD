"""Verify the placement diagnostic link and isolate its data-only runtime paths."""
import copy
import json
from pathlib import Path
import re
import subprocess

from prepare_exterior_heap_wp1435 import ROOT, BASE, BASE_SHA, BULLET, HEADER, digest
from build_exterior_heap_trace_wp1435 import OUT
from build_intro_media_wp1415 import SDK
from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from reproduce_native_link_wp1316 import archive_members


def main():
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = checked.get(str(path)) or digest(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    native_path = OUT/'candidate-identity.json'; native = read(native_path)
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    object_audit = read(native['object_audit'], native['object_audit_sha256'])
    assert object_audit['native_object_verification_passed']
    for record in (object_audit,):
        for p, h in record['checked_files_sha256'].items(): watch(p, h)
    for record in (native, compiled):
        assert record['inputs_unchanged'] and record['source_restored'] and not record['changed_inputs']
        for key in ('watched_input_sha256', 'protected_original_sha256'):
            for p, h in record[key].items(): watch(p, h)
    assert native['baseline_sha256'] == native['parent_identity_sha256'] == BASE_SHA
    assert native['link_passed'] and native['full_control_relink_performed'] and native['control_reproduced_exactly']
    assert native['control_sha256'] == base['raw_sha256']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (4, 56)
    assert native['units'] == compiled['units'] and len(native['units']) == 60
    old = {row['target']: row for row in base['units']}
    current = {row['target']: row for row in native['units']}
    targets = set(compiled['objects'])
    assert len(targets)==4 and current.keys()==old.keys()|targets
    assert all(row == old[name] for name, row in current.items() if name not in targets)
    for row in current.values(): watch(row['candidate_object'], row['candidate_sha256'])
    for key in ('sdl_archive', 'sdl_archive_sha256', 'source_identity',
        'source_identity_sha256', 'ffmpeg_replacements', 'ps3_queued_frames', 'ps3_display_slots',
        'intro_rgba_queue_ceiling_bytes', 'png_archive', 'png_archive_sha256'):
        assert native[key] == base[key], key
    controls = copy.deepcopy(base['retained_root_controls'])
    engine = copy.deepcopy(base['engine_applied_copies'])
    source = read(native['source_manifest'], native['source_manifest_sha256'])
    for row in source['files']:
        group = controls if row['group']=='root' else engine
        group[row['destination']] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    controls[str(ROOT/HEADER)]=dict(path=source['helper'],sha256=source['helper_sha256'])
    assert native['retained_root_controls'] == controls and native['engine_applied_copies'] == engine
    for group in ('retained_root_controls', 'engine_applied_copies'):
        for row in native[group].values(): watch(row['path'], row['sha256'])
    command = list(base['link_command'])
    bullet_archive=BULLET/'build-ppu/src/BulletCollision/libBulletCollision.a'
    original_archives=list(base['archives'])
    assert len(native['archives']) == len(original_archives) == 5
    duplicate_names = []
    for before, after in zip(original_archives, native['archives']):
        assert before['original'] == after['original']
        assert after['baseline_control_reproduced_exactly'] and after['baseline_control_sha256'] == before['sha256']
        assert after['ordered_members_verified'] and set(after['replaced_members']) == set(before['replaced_members']) | {Path(t).name for t in targets if current[t]['archive']==after['original']}
        if not after['changed_members']: assert after['sha256'] == before['sha256']
        else: assert sorted(after['changed_members']) == sorted(Path(t).name for t in targets if current[t]['archive']==after['original'])
        members = archive_members(Path(after['original']))
        duplicate_names.extend(dict(archive=after['original'], name=name,
            hashes=[h for n, h in members if n == name]) for name in after['replaced_members']
            if sum(n == name for n, h in members) > 1)
        assert command.count(before['path']) == 1
        command[command.index(before['path'])] = after['path']
    control_command = list(command)
    control_command[control_command.index('-o')+1] = native['control_link_command'][native['control_link_command'].index('-o')+1]
    assert control_command == native['control_link_command']
    raw = watch(OUT/'openmw-wp1435-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o')+1] = str(raw); assert command == native['link_command']
    executed = list(command)
    executed[executed.index('-o')+1] = native['executed_link_command'][native['executed_link_command'].index('-o')+1]
    assert executed == native['executed_link_command']
    linked = watch(OUT/'openmw-wp1435-v1-linked.elf')
    for line in watch(OUT/'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1); watch(p, h)
    final = watch(OUT/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    restored = read(OUT/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    verifier = watch(ROOT/'tools/verify_ps3_linked_elf_import_table.py')
    imports = json.loads(subprocess.check_output(['python3', str(verifier), str(linked)]))
    assert imports['passed'] and imports['import_count_total'] == 585
    size_tool = watch(Path(command[0]).with_name('ppu-size'))
    size_text = subprocess.check_output([str(size_tool), str(BASE.parent/'openmw-wp1434-v1-raw.elf'), str(raw)], text=True)
    sizes = [list(map(int, line.split()[:3])) for line in size_text.splitlines()[1:]]
    assert len(sizes) == 2 and 0 <= sizes[1][2]-sizes[0][2] <= 256
    (OUT/'size-comparison.txt').write_bytes(size_text.encode()); watch(OUT/'size-comparison.txt')
    watch(__file__)
    audit = dict(work_package='WP-1435', verification_passed=True,
        native_identity=str(native_path), native_identity_sha256=digest(native_path),
        linked_sha256=digest(linked), raw_sha256=digest(raw), eboot_sha256=digest(OUT/'EBOOT.BIN'),
        full_control_relink_performed=True, control_reproduced_exactly=True,
        control_sha256=native['control_sha256'], rebuilt_game_objects=4, retained_game_objects=56,
        source_restored=True, import_count=585, size_parent=sizes[0], size_candidate=sizes[1],
        duplicate_selected_archive_basenames=duplicate_names, runtime_tested=False,
        placement_trace_runtime_verified=False, physical_ps3_evidence=False, hardware_freeze_resolved=False,
        checked_files_sha256=checked)
    audit_path = ROOT/'reports/renderer/wp1435-exterior-heap-link-audit-v1.json'
    assert not audit_path.exists(); audit_path.write_bytes((json.dumps(audit, indent=2)+'\n').encode())
    boot = read(ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json')
    before = linked.read_bytes(); after = before; code = executable_ranges(before); replacements = []
    probes = set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)', before))
    assert len(probes) == boot['compiled_absolute_probe_count'] == 148
    for change in boot['replacements']:
        destination = change['new'].replace('1369', '1435')
        old, new = change['old'].encode()+b'\0', destination.encode()+b'\0'
        assert len(old) == len(new) and old != new and new not in after
        offsets = [m.start() for m in re.finditer(re.escape(old), after)]
        assert len(offsets) == len(change['offsets'])
        assert all(not(offset < b and offset+len(old) > a) for offset in offsets for a, b in code)
        after = after.replace(old, new)
        replacements.append(dict(old=change['old'], new=destination, offsets=offsets))
    assert len(replacements) == 152 and len(before) == len(after) and len(code) == 5
    assert all(before[a:b] == after[a:b] for a, b in code)
    for name in ('w1372_rsx_wait_trace', 'w1374_gpu_progress', 'w1375_new_game_trace', 'w1402_cell_load_trace'):
        assert ('/dev_hdd0/tmp/openmw_ps3_'+name+'.txt').encode()+b'\0' in after
    after=after.replace(b'openmw_ps3_w1427_bullet_sweep.txt',b'openmw_ps3_w1435_bullet_sweep.txt')
    assert all(before[a:b] == after[a:b] for a,b in code)
    from build_main_stack_wp1428 import parameters
    parameters(raw.read_bytes(),None); parameters(after,None)
    iso = ROOT/'artifacts/diagnostics/wp1435-exterior-heap-isolated-nativepack-v1'
    assert not iso.exists(); iso.mkdir()
    isolated = iso/'openmw-wp1435-runtime-linked.elf'; isolated.write_bytes(after)
    imports = json.loads(subprocess.check_output(['python3', str(verifier), str(isolated)]))
    assert imports['passed'] and imports['import_count_total'] == 585
    subprocess.run([str(SDK/'bin/make_self_npdrm'), str(isolated), str(iso/'EBOOT.BIN'),
        'UP0001-OMWP00010_00-0000000000000000'], check=True)
    boot.update(work_package='WP-1435-RUNTIME-ISOLATION', source_sha256=digest(linked),
        linked_sha256=digest(isolated), eboot_sha256=digest(iso/'EBOOT.BIN'), bytes=len(after),
        replacements=replacements, native_identity_sha256=digest(native_path),
        native_audit_sha256=digest(audit_path), fresh_profile='OPENMWPS3-W1435',
        hardware_freeze_resolved=False, hardware_package_promoted=False, isolation_tool_sha256=digest(__file__),
        code_sections_unchanged=5, imports_passed=True)
    (iso/'boot-isolation.json').write_bytes((json.dumps(boot, indent=2)+'\n').encode())
    print('WP1435_NATIVE_ISOLATION_PASS imports=585 full_control_exact=1 rebuilt=4 retained=56', flush=True)


if __name__ == '__main__':
    main()
