"""Compile radial native fog in isolation, checking the existing shader interface."""
from pathlib import Path
import json
import subprocess
from build_shader_pack import compile_stage, verify_toolchain, sha256_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/diagnostics/wp1444-radial-fog-v1'
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')


def main():
    OUT.mkdir(exist_ok=False)
    lock = json.loads((ROOT / 'config/shader-toolchain-lock.json').read_text())
    cg, lib = verify_toolchain(SDK, Path('/home/kevums/.local/cg/usr/lib/x86_64-linux-gnu'), lock)
    rows = []
    for name in ('world_lit', 'terrain_base', 'terrain_blend'):
        original = ROOT / f'platform/ps3/shader_pack/sources/{name}.fcg'
        source = OUT / 'source' / original.name
        source.parent.mkdir(exist_ok=True)
        old = original.read_text()
        needle = '(abs(viewPosition.z) - fogStart)'
        assert old.count(needle) == 1
        # A spherical endpoint covers the horizontal streaming circle even at
        # the frustum edges and when the camera pitches. Shadow depth is unchanged.
        source.write_text(old.replace(needle, '(length(viewPosition) - fogStart)'))
        before = compile_stage(ROOT, OUT / 'control', cg, lib, 'fragment',
            original.relative_to(ROOT).as_posix(), ['-f', '-d', '-e', 'main'])
        after = compile_stage(OUT, OUT / 'radial', cg, lib, 'fragment',
            source.relative_to(OUT).as_posix(), ['-f', '-d', '-e', 'main'])
        for category in ('inputs', 'outputs', 'samplers', 'constants'):
            def interface(row):
                return sorted((r['name'], r['type'], r['semantic'], r['referenced'])
                    for r in row['reflection'][category])
            assert interface(before) == interface(after), (name, category)
        assert after['reflection']['profile'] == before['reflection']['profile']
        assembly = OUT / f'{name}_fpo.S'
        subprocess.run(['python3', str(ROOT / 'tools/embed_binary_as_asm.py'),
            str(OUT / 'radial' / f'{name}.fpo'), str(assembly), '--symbol', f'{name}_fpo'], check=True)
        obj = OUT / f'{name}_fpo.S.obj'
        subprocess.run([str(SDK / 'ppu/bin/ppu-gcc'), '-c', str(assembly), '-o', str(obj)], check=True)
        rows.append(dict(name=name, before=before, after=after, object=str(obj),
            object_sha256=sha256_file(obj), interface_unchanged=True))
        print(name, before['reflection']['instructions'], '->', after['reflection']['instructions'], flush=True)
    (OUT / 'result.json').write_text(json.dumps(dict(passed=True, shaders=rows,
        native_runtime_tested=False), indent=2) + '\n')


if __name__ == '__main__':
    main()
