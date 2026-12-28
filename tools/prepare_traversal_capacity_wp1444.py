"""Reproduce native cache-layout consumers before expanding their entry tables."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess

from control_additive_fog_units_wp1319 import isolated_compile, sdk_environment

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-capacity-control-v1'
SOURCE = ART / 'wp1444-traversal-source-v16'
ENGINE_SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
ALIAS = Path('/home/kevums/.cache/openmw-ps3/repo-link')
HEADER = 'platform/ps3/rsx/RsxNativeWorldBackend.hpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalize(path):
    path = Path(os.path.normpath(path))
    return ROOT / path.relative_to(ALIAS) if path.is_relative_to(ALIAS) else path


def main():
    assert not OUT.exists() and not SOURCE.exists()
    observed = json.loads((ROOT / 'reports/input/wp1444-traversal-candidate-0018-render.json').read_text())
    assert observed['summary']['process_closed']
    end = observed['summary']['routes']['0']['last']
    assert int(end['texture_evictions']) >= 500 and int(end['geometry_evictions']) >= 500
    assert int(end['skipped']) == 0
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    controls = base['engine_applied_copies'] | base['retained_root_controls']
    selected = [u for u in base['units'] if any(str(normalize(p)) == str(ROOT / HEADER)
                for p in u['dependency_paths'])]
    expected = {'GameShellBootstrap.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj',
                'RsxNativeWorldBackend.cpp.obj', 'RsxRenderDevice.cpp.obj'}
    assert {Path(u['target']).name for u in selected} == expected and len(selected) == 4
    OUT.mkdir()
    control_root = OUT / 'source'
    copied = {}
    for unit in selected:
        for value in unit['dependency_paths'] + [unit['compile_command'][unit['compile_command'].index('-c') + 1]]:
            path = normalize(value)
            relative = None
            for prefix in (ROOT, ENGINE_SOURCE):
                if path.is_relative_to(prefix):
                    name = path.relative_to(prefix)
                    if name.parts[0] in ('apps', 'components', 'platform'):
                        relative = name
                    break
            if relative is None or str(path) in copied:
                continue
            retained = controls.get(str(path))
            original = Path(retained['path']) if retained else path
            if retained:
                assert digest(original) == retained['sha256'], path
            target = control_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
            copied[str(path)] = dict(path=str(target), sha256=digest(target))
    rows = []
    for unit in selected:
        name = Path(unit['target']).name
        output = OUT / name
        command = isolated_compile(unit['compile_command'], output)
        original_source = normalize(command[command.index('-c') + 1])
        source = Path(copied[str(original_source)]['path'])
        command[command.index('-c') + 1] = str(source)
        # Preserve __FILE__ spelling from the original command for an exact object control.
        original_spelling = unit['compile_command'][unit['compile_command'].index('-c') + 1]
        command[1:1] = ['-I', str(control_root),
            '-ffile-prefix-map=' + str(source) + '=' + original_spelling]
        run = subprocess.run(command, cwd=unit['build'], env=sdk_environment(command),
                             text=True, capture_output=True)
        (OUT / (name + '.log')).write_text(run.stdout + run.stderr)
        run.check_returncode()
        exact = digest(output) == unit['candidate_sha256']
        rows.append(dict(target=unit['target'], command=command, object=str(output),
                         source=str(source), original_sha256=unit['candidate_sha256'],
                         sha256=digest(output), exact=exact))
        print(name, 'exact native control:', exact, flush=True)
        (OUT / 'partial.json').write_text(json.dumps(dict(units=rows), indent=2) + '\n')
        assert exact, name
    shutil.copytree(ART / 'wp1444-traversal-source-v15', SOURCE)
    # Bring every rebuilt consumer's baseline dependencies into the coherent source tree.
    for original, row in copied.items():
        relative = Path(row['path']).relative_to(control_root)
        target = SOURCE / relative
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(row['path'], target)
    path = SOURCE / HEADER
    old = path.read_text()
    assert old == (control_root / HEADER).read_text()
    new = old.replace('MaxGeometryResources = 1089;', 'MaxGeometryResources = 1665;')
    new = new.replace('MaxTextureResources = 385;', 'MaxTextureResources = 642;')
    a = new.index('        // The corrected nearby view thrashes')
    b = new.index('        static constexpr std::size_t MaxTextureResources', a)
    new = new[:a] + '''        // The 6,144-unit traversal exceeds the old entry tables while using
        // less than 5 MiB of texture data. Keep 1,024 world geometries and 512
        // world textures, without changing byte budgets or fixed UI reservations.
''' + new[b:]
    path.write_text(new)
    manifest = SOURCE / 'wp1444-source.json'
    names = set(json.loads(manifest.read_text())) | {HEADER}
    manifest.write_text(json.dumps({n: digest(SOURCE/n) for n in sorted(names)}, indent=2) + '\n')
    report = dict(passed=True, controls_exact=True, units=rows, copied_inputs=copied,
                  world_geometry_slots=1024, world_texture_slots=512,
                  geometry_budget_bytes=64*1024*1024, texture_budget_bytes=64*1024*1024,
                  candidate_header_sha256=digest(path), runtime_tested=False)
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
