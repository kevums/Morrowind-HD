"""Select audited native shader objects after reproducing the control link."""
from pathlib import Path
import shutil
import subprocess


def select_fog(root, archives, ar, scratch, read, watch, digest, members):
    result = read(root / 'artifacts/diagnostics/wp1444-radial-fog-v2/result.json')
    assert result['passed'] and len(result['shaders']) == 3
    rsx = [a for a in archives if Path(a['original']).name == 'libopenmw_ps3_rsx_runtime.a']
    assert len(rsx) == 1
    archive = rsx[0]
    before = members(Path(archive['path']))
    changes = {}
    rows = []
    for shader in result['shaders']:
        assert shader['interface_unchanged']
        name = shader['name']
        source = root / shader['before']['source']
        watch(source, shader['before']['source_sha256'])
        obj = watch(shader['object'], shader['object_sha256'])
        member = f'{name}.fpo.S.obj'
        assert sum(n == member for n, h in before) == 1, member
        control = scratch / 'fog' / ('control-' + member)
        control.parent.mkdir(exist_ok=True)
        control.write_bytes(subprocess.check_output([str(ar), 'p', archive['path'], member]))
        control_payload = control.with_suffix('.bin')
        subprocess.run([str(ar.with_name('ppu-objcopy')), '--dump-section',
                        '.rodata=' + str(control_payload), str(control)], check=True)
        assert digest(control_payload) == shader['before']['microcode_sha256'], name
        destination = scratch / 'fog' / member
        shutil.copyfile(obj, destination)
        changes[member] = digest(destination)
        rows.append(dict(name=name, member=member, object=str(obj),
                         object_sha256=digest(obj), interface_unchanged=True))
    subprocess.run([str(ar), 'rD', archive['path'],
                    *[str(scratch / 'fog' / n) for n in changes]], check=True)
    assert members(Path(archive['path'])) == [(n, changes.get(n, h)) for n, h in before]
    archive['sha256'] = digest(archive['path'])
    archive['changed_members'] = sorted(set(archive['changed_members']) | changes.keys())
    return rows
