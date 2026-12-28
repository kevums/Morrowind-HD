"""Link the combined WP1437-1439 hardware candidate without modifying build inputs."""
import hashlib
import json
import os
import re
import shlex
from pathlib import Path
import shutil
import subprocess

from control_additive_fog_units_wp1319 import ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members
from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from build_main_stack_wp1428 import parameters

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
BASE = ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json'
OUT = ART / 'wp1443-revisit-nativepack-v3'
SCRATCH = Path('/home/kevums/.cache/openmw-ps3/wp1443-revisit-link-v3')
SOURCE = ART / 'wp1443-revisit-source-v2'
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
CONTENT_ID = 'UP0001-OMWP00010_00-0000000000000000'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def object_dependencies(obj):
    raw = Path(str(obj) + '.d').read_text().replace('\\\n', ' ')
    alias = Path('/home/kevums/.cache/openmw-ps3/repo-link')
    result = set()
    for name in shlex.split(raw.partition(':')[2]):
        path = Path(name)
        path = Path(os.path.normpath(path if path.is_absolute() else ENGINE / path))
        if path.is_relative_to(alias):
            path = ROOT / path.relative_to(alias)
        result.add(str(path))
    return result


def main():
    assert not OUT.exists() and not SCRATCH.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = checked.get(str(path)) or digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path):
        return json.loads(watch(path).read_text())

    base = read(BASE)
    watch(BASE, '9b6970b32d9782667d6fa90302bd46d2d1efa2372dfe7c2c95219fdd8dbdfd26')
    host = read(ART / 'wp1439-draw-distance-host-v1/result.json')
    assert host['passed'] and host['asan_ubsan']
    ui = read(ROOT / 'reports/renderer/wp1437-ui-qol-checks.json')
    menu = read(ROOT / 'reports/renderer/wp1438-mainmenu-checks.json')
    assert ui['cursor_asan_ubsan_passed'] and ui['wallpaper_tests_passed'] == 2
    refinement = read(ART / 'wp1441-ui-refinement-host-v1/result.json')
    assert refinement['passed'] and refinement['asan_ubsan']
    superseded = {'platform/ps3/ui/MainMenuModel.hpp', 'tests/renderer/test_mainmenu_model_wp1438.cpp'}
    for result in (ui, menu):
        for name, h in result['source_sha256'].items():
            if name not in superseded:
                watch(ROOT / name, h)
    for name, h in refinement['source_sha256'].items():
        watch(ROOT / name, h)
    pressure = read(ART / 'wp1442-working-set-host-v1/result.json')
    assert pressure['passed'] and pressure['asan_ubsan']
    watch(ROOT / 'platform/ps3/world/ExteriorWorkingSet.hpp', pressure['header_sha256'])
    revisit = read(ART / 'wp1443-revisit-host-v2/result.json')
    assert revisit['passed'] and revisit['asan_ubsan']
    for name, h in revisit['tested_source_sha256'].items():
        watch(SOURCE / name, h)
    selected = {}
    for path in (ART / 'wp1443-revisit-objects-v2/result.json',):
        result = read(path)
        assert result['passed']
        for unit in result['units']:
            assert unit['passed']
            selected[unit['target']] = unit
    assert len(selected) == 22, len(selected)
    # Verify actual consumed copies of the changed headers, not merely the -I order.
    checked_headers = set()
    source_prefix = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
    candidate_roots = [p for p in ART.iterdir() if p.name.startswith(('wp1437-ui-qol-source-',
                       'wp1438-mainmenu-source-', 'wp1439-draw-distance-source-', 'wp1440-ui-streaming-source-', 'wp1441-ui-refinement-source-', 'wp1442-working-set-source-', 'wp1443-revisit-source-'))]
    for target, unit in selected.items():
        watch(unit['source'], unit['source_sha256'])
        command = unit['command']
        obj = watch(command[command.index('-o') + 1], unit.get('object_sha256'))
        unit['object'] = str(obj)
        unit['object_sha256'] = digest(obj)
        for name in object_dependencies(obj):
            path = Path(name)
            if name in checked_headers:
                continue
            checked_headers.add(name)
            relative = None
            for root in candidate_roots + [source_prefix, ROOT]:
                if path.is_relative_to(root):
                    relative = path.relative_to(root)
                    break
            if relative is not None and (SOURCE / relative).exists():
                assert digest(path) == digest(SOURCE / relative), ('Candidate dependency mismatch', target, name)
                watch(path)
            elif relative is not None:
                original = (ROOT if relative.parts[0] == 'platform' else source_prefix) / relative
                retained = (base['engine_applied_copies'] | base['retained_root_controls']).get(str(original))
                if retained:
                    watch(retained['path'], retained['sha256'])
                    watch(path, retained['sha256'])
    old_units = {u['target']: u for u in base['units']}
    original_members = {a['original']: archive_members(watch(a['original'])) for a in base['archives']}
    for target, unit in selected.items():
        original_obj = watch(ENGINE / target)
        member = (Path(target).name, digest(original_obj))
        owners = [name for name, members in original_members.items() if member in members]
        assert len(owners) == 1, (target, owners)
        unit['archive'] = owners[0]
        unit['member'] = member[0]
        assert sum(n == member[0] for n, h in original_members[owners[0]]) == 1, member
    for unit in base['units']:
        watch(unit['candidate_object'], unit['candidate_sha256'])
    command = list(base['link_command'])
    compiler = watch(command[0])
    ar = watch(compiler.with_name('ppu-ar'))
    for argument in command:
        if argument.endswith(('.a', '.obj')) and argument not in {a['path'] for a in base['archives']}:
            watch(Path(argument) if Path(argument).is_absolute() else ENGINE / argument)
    OUT.mkdir(parents=True)
    SCRATCH.mkdir(parents=True)
    archives = []
    for index, old in enumerate(base['archives']):
        archive = SCRATCH / (str(index) + '-' + Path(old['original']).name)
        shutil.copyfile(old['original'], archive)
        replacements = [u['candidate_object'] for u in base['units'] if u['archive'] == old['original']]
        if replacements:
            subprocess.run([str(ar), 'rD', str(archive), *replacements], check=True)
        assert digest(archive) == old['sha256'], ('Control archive mismatch', archive)
        assert command.count(old['path']) == 1
        command[command.index(old['path'])] = str(archive)
        archives.append(dict(original=old['original'], path=str(archive), control_sha256=digest(archive)))
    control = SCRATCH / 'control-raw.elf'
    command[command.index('-o') + 1] = str(control)
    print('WP1443: reproducing complete WP1436 executable', flush=True)
    subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
    assert digest(control) == base['raw_sha256'], 'Control executable mismatch'
    print('WP1443: control executable matches exactly; selecting 22 changed units', flush=True)
    for index, (target, unit) in enumerate(selected.items()):
        normalized = SCRATCH / 'objects' / str(index) / unit['member']
        normalized.parent.mkdir(parents=True)
        shutil.copyfile(unit['object'], normalized)
        unit['link_object'] = str(normalized)
    for archive in archives:
        changes = [u for u in selected.values() if u['archive'] == archive['original']]
        before = archive_members(Path(archive['path']))
        if changes:
            subprocess.run([str(ar), 'rD', archive['path'], *[u['link_object'] for u in changes]], check=True)
        hashes = {u['member']: u['object_sha256'] for u in changes}
        assert archive_members(Path(archive['path'])) == [(n, hashes.get(n, h)) for n, h in before]
        archive.update(sha256=digest(archive['path']), changed_members=sorted(hashes))
    raw = OUT / 'openmw-wp1443-raw.elf'
    temporary = SCRATCH / raw.name
    command[command.index('-o') + 1] = str(temporary)
    subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
    shutil.copyfile(temporary, raw)
    assert digest(raw) == digest(temporary)
    parameters(raw.read_bytes(), None)
    subprocess.run(['python3', str(ROOT / 'tools/verify_ps3_inline_savres.py'),
                    '--objdump', str(SDK / 'ppu/bin/ppu-objdump'), str(raw)], check=True)
    linked = SCRATCH / 'openmw-wp1443-linked.elf'
    shutil.copyfile(raw, linked)
    subprocess.run([str(SDK / 'ppu/bin/ppu-strip'), str(linked)], check=True)
    subprocess.run([str(SDK / 'bin/sprxlinker'), str(linked)], check=True)
    verifier = ROOT / 'tools/verify_ps3_linked_elf_import_table.py'
    imports = json.loads(subprocess.check_output(['python3', str(verifier), str(linked)]))
    assert imports['passed'] and imports['import_count_total'] == 585
    # Retain the established isolation from obsolete installed diagnostic flags.
    # Only data strings change; executable sections and process parameters do not.
    boot = read(ART / 'wp1436-exterior-heap-isolated-nativepack-v1/boot-isolation.json')
    before = linked.read_bytes()
    after = before
    code = executable_ranges(before)
    changes = []
    pairs = [(r['old'], r['new'].replace('1436', '1443')) for r in boot['replacements']]
    pairs.append(('openmw_ps3_w1427_bullet_sweep.txt', 'openmw_ps3_w1443_bullet_sweep.txt'))
    for old, new in pairs:
        a, b = old.encode() + b'\0', new.encode() + b'\0'
        assert len(a) == len(b) and a != b and b not in after
        offsets = [m.start() for m in re.finditer(re.escape(a), after)]
        assert offsets, old
        assert all(not (offset < end and offset + len(a) > start) for offset in offsets for start, end in code)
        after = after.replace(a, b)
        changes.append(dict(old=old, new=new, offsets=offsets))
    assert all(before[start:end] == after[start:end] for start, end in code)
    assert b'OPENMWPS3-W1443\0' in after
    parameters(after, None)
    isolated = OUT / 'openmw-wp1443-runtime-linked.elf'
    isolated.write_bytes(after)
    imports = json.loads(subprocess.check_output(['python3', str(verifier), str(isolated)]))
    assert imports['passed']
    subprocess.run([str(SDK / 'bin/make_self_npdrm'), str(isolated), str(OUT / 'EBOOT.BIN'), CONTENT_ID], check=True)
    changed = [p for p, h in checked.items() if digest(p) != h]
    assert not changed, changed
    report = dict(work_package='WP-1443', passed=True, baseline=str(BASE), baseline_sha256=digest(BASE),
        control_reproduced_exactly=True, control_sha256=digest(control), selected_units=list(selected.values()),
        archives=archives, link_command=command, raw_sha256=digest(raw), linked_sha256=digest(isolated),
        eboot_sha256=digest(OUT / 'EBOOT.BIN'), imports=imports, fresh_profile='OPENMWPS3-W1443',
        data_replacements=changes, executable_sections_unchanged=len(code), process_parameter_segment_empty=True,
        inputs_unchanged=True, checked_input_sha256=checked, rpcs3_run=False, hardware_tested=False)
    (OUT / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    print('WP1443: combined native executable ready; imports and data isolation verified', flush=True)


if __name__ == '__main__':
    main()
