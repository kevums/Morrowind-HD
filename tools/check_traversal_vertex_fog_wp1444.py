"""Check that native fog inputs come from the retained vertex shader sources."""
from pathlib import Path
import json
import subprocess
from build_shader_pack import compile_stage, verify_toolchain, sha256_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/diagnostics/wp1444-vertex-fog-control-v1'
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')

def main():
    assert not OUT.exists()
    OUT.mkdir()
    identity = json.loads((ROOT / 'artifacts/diagnostics/wp1444-traversal-nativepack-v18/candidate-identity.json').read_text())
    archive = next(a for a in identity['archives'] if a['original'].endswith('/libopenmw_ps3_rsx_runtime.a'))
    assert sha256_file(Path(archive['path'])) == archive['sha256']
    cg, lib = verify_toolchain(SDK, Path('/home/kevums/.local/cg/usr/lib/x86_64-linux-gnu'),
                              json.loads((ROOT / 'config/shader-toolchain-lock.json').read_text()))
    rows = []
    for name in ['world_lit','terrain_base','terrain_blend']:
        rebuilt = compile_stage(ROOT, OUT / name, cg, lib, 'vertex',
            f'platform/ps3/shader_pack/sources/{name}.vcg', ['-v','-d','-e','main'])
        obj = OUT / (name + '.obj')
        obj.write_bytes(subprocess.check_output([str(SDK / 'ppu/bin/ppu-ar'), 'p', archive['path'], name+'.vpo.S.obj']))
        payload = OUT / (name + '.vpo')
        subprocess.run([str(SDK / 'ppu/bin/ppu-objcopy'), '--dump-section','.rodata='+str(payload),str(obj)],check=True)
        rows.append(dict(name=name, compiled=rebuilt, retained_sha256=sha256_file(payload),
                         exact=sha256_file(payload)==rebuilt['microcode_sha256']))
    result = dict(passed=all(r['exact'] for r in rows), shaders=rows)
    (OUT / 'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps([dict(name=r['name'],exact=r['exact']) for r in rows]))

if __name__=='__main__': main()
