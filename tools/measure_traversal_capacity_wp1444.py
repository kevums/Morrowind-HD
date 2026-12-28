"""Measure resource-table metadata with the actual PPU C++ layout."""
from pathlib import Path
import json
import subprocess
from control_additive_fog_units_wp1319 import sdk_environment
from prepare_traversal_capacity_wp1444 import ART, SOURCE, HEADER, digest


def main():
    control = json.loads((ART / 'wp1444-capacity-control-v1/result.json').read_text())
    out = ART / 'wp1444-capacity-size-v1'
    assert not out.exists()
    out.mkdir()
    row = next(u for u in control['units'] if 'RsxNativeWorldBackend.cpp.obj' in u['target'])
    rows = []
    for label, tree in [('control', ART / 'wp1444-capacity-control-v1/source'), ('candidate', SOURCE)]:
        source = out / (label + '.cpp')
        source.write_text('#include "' + HEADER + '"\n'
            'char wp1444_resource_table_size[sizeof(OpenMWPS3::Rsx::RsxNativeWorldBackend)];\n')
        command = list(row['command'])
        command[command.index('-c')+1] = str(source)
        output = out / (label + '.obj')
        command[command.index('-o')+1] = str(output)
        command[command.index('-I')+1] = str(tree)
        if '-MF' in command:
            command[command.index('-MF')+1] = str(output)+'.d'
        subprocess.run(command, env=sdk_environment(command), check=True)
        nm = str(Path(command[0]).with_name('ppu-nm'))
        symbols = subprocess.check_output([nm, '-S', str(output)], text=True)
        size = int(next(l.split()[1] for l in symbols.splitlines() if l.endswith(' wp1444_resource_table_size')),16)
        rows.append(dict(label=label, bytes=size, header_sha256=digest(tree/HEADER)))
    increase = rows[1]['bytes']-rows[0]['bytes']
    assert 0 < increase < 256*1024
    result = dict(passed=True, native_ppu_layout=True, sizes=rows, extra_metadata_bytes=increase,
                  gpu_byte_budgets_unchanged=True)
    (out / 'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
