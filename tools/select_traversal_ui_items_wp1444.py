"""Replace exactly one MyGUI archive member after the full baseline link control."""
from pathlib import Path
import shutil
import subprocess


def select_ui_items(root, command, archives, ar, scratch, read, watch, digest, members):
    art=root/'artifacts/diagnostics'
    native=read(art/'wp1444-ui-items-native-v2/result.json')
    host=read(art/'wp1444-ui-items-host-v2/result.json')
    assert native['passed'] and native['control_exact'] and host['passed'] and host['asan_ubsan']
    candidate=next(u for u in native['units'] if u['name']=='candidate')
    control=next(u for u in native['units'] if u['name']=='control')
    assert candidate['object_sha256'] != control['object_sha256']
    watch(candidate['source'],host['source_sha256'])
    watch(candidate['object'],candidate['object_sha256'])
    watch(control['object'],control['object_sha256'])
    # A changed __FILE__ string alone changes an object hash. Verify that the
    # native function itself includes the added calls; standalone MyGUI uses
    # __PPU__, not the engine's explicitly supplied __PSL1GHT__ define.
    nm=ar.with_name('ppu-nm')
    symbol='_ZN5MyGUI10RenderItem14renderToTargetEPNS_13IRenderTargetEb'
    def function_size(obj):
        row=next(line.split() for line in subprocess.check_output([str(nm),'-S',obj],text=True).splitlines()
            if line.endswith(' '+symbol))
        return int(row[1],16)
    sizes={u['name']:function_size(u['object']) for u in (control,candidate)}
    assert sizes['candidate'] > sizes['control'], sizes
    watch(art/'wp1444-traversal-source-v14/components/myguiplatform/myguirendermanager.cpp',
        host['ui_buffer_source_sha256'])
    original=watch(native['archive'],native['archive_sha256'])
    assert command.count(str(original))==1
    archive=scratch/'ui-items-libMyGUIEngineStatic.a'
    shutil.copyfile(original,archive)
    before=members(archive)
    expected=(native['member'],native['control_member_sha256'])
    assert before.count(expected)==1
    subprocess.run([str(ar),'rD',str(archive),candidate['object']],check=True)
    assert members(archive)==[(n,candidate['object_sha256'] if (n,h)==expected else h) for n,h in before]
    command[command.index(str(original))]=str(archive)
    row=dict(original=str(original),path=str(archive),control_sha256=native['archive_sha256'],
        sha256=digest(archive),changed_members=[native['member']])
    archives.append(row)
    return dict(native=native,host=host,archive=row,native_function_bytes=sizes)
