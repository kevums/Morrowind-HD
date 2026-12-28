"""Materialize view coordinates before arithmetic in the pinned RSX assembler.

Its DP3 input rule disables perspective correction for texture-coordinate
inputs. A MOV into a full-precision temporary keeps the view-space distance
calculation independent of that rule, without changing the shader interface.
"""
from pathlib import Path
import json
import re
import subprocess
from build_shader_pack import compile_stage, verify_toolchain, sha256_file

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-radial-fog-v2'
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')


def main():
    assert not OUT.exists()
    OUT.mkdir()
    cg, lib = verify_toolchain(SDK, Path('/home/kevums/.local/cg/usr/lib/x86_64-linux-gnu'),
        json.loads((ROOT / 'config/shader-toolchain-lock.json').read_text()))
    prior = json.loads((ART / 'wp1444-radial-fog-v1/result.json').read_text())
    rows = []
    for shader in prior['shaders']:
        name = shader['name']
        old_dump = ART / 'wp1444-radial-fog-v1/radial' / (name + '.fpo.dump')
        assert sha256_file(old_dump) == shader['after']['dump_sha256']
        text = old_dump.read_text()
        # Assemble an unchanged control first, rather than assuming the dump
        # describes the executable microcode that was actually tested.
        control = OUT / 'control-source' / (name + '.asm')
        control.parent.mkdir(exist_ok=True)
        control.write_text(text)
        before = compile_stage(OUT, OUT / 'control', cg, lib, 'fragment',
            control.relative_to(OUT).as_posix(), ['-f', '-a', '-d'])
        assert before['microcode_sha256'] == shader['after']['microcode_sha256'], name
        register = max(map(int, re.findall(r'\bR(\d+)\b', text))) + 1
        # Full and half registers share storage. Assert the new full register
        # does not overlap any declared half register in these pinned programs.
        assert register > max(map(int, re.findall(r'\bH(\d+)\b', text))) // 2
        coord = 'fragment.texcoord[' + ('2' if name == 'terrain_blend' else '1') + ']'
        assert re.search(r'DP3R\s+R\d+\.\w, ' + re.escape(coord) + ', ' + re.escape(coord), text)
        text = text.replace(coord, 'R' + str(register))
        marker = 'OUTPUT oCol = result.color;'
        assert text.count(marker) == 1
        text = text.replace(marker, f'TEMP R{register};\n' + marker
                            + f'\nMOVR R{register}.xyz, {coord};')
        # The assembler uses the declarations, not the instruction-count comment.
        text = re.sub(r'# (\d+) instructions', lambda m: '# ' + str(int(m[1])+1) + ' instructions', text)
        source = OUT / 'source' / (name + '.asm')
        source.parent.mkdir(exist_ok=True)
        source.write_text(text)
        after = compile_stage(OUT, OUT / 'radial', cg, lib, 'fragment',
            source.relative_to(OUT).as_posix(), ['-f', '-a', '-d'])
        for category in ('inputs', 'outputs', 'samplers', 'constants'):
            interface = lambda row: sorted((r['name'],r['type'],r['semantic'],r['referenced'])
                                          for r in row['reflection'][category])
            assert interface(before) == interface(after), (name, category)
        assembly = OUT / (name + '_fpo.S')
        subprocess.run(['python3',str(ROOT / 'tools/embed_binary_as_asm.py'),
            str(OUT / 'radial' / (name+'.fpo')),str(assembly),'--symbol',name+'_fpo'],check=True)
        obj = OUT / (name+'_fpo.S.obj')
        subprocess.run([str(SDK / 'ppu/bin/ppu-gcc'),'-c',str(assembly),'-o',str(obj)],check=True)
        rows.append(dict(name=name,before=shader['before'],after=after,
                         radial_control=before,object=str(obj),object_sha256=sha256_file(obj),
                         interface_unchanged=True,extra_full_precision_temporary=register))
        print(name, 'exact radial control; view-coordinate MOV inserted',flush=True)
    (OUT/'result.json').write_text(json.dumps(dict(passed=True,shaders=rows,
        native_runtime_tested=False),indent=2)+'\n')


if __name__ == '__main__': main()
