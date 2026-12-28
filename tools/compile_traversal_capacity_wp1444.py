"""Rebuild all four consumers of the expanded native resource tables."""
from pathlib import Path
import json
import subprocess
from control_additive_fog_units_wp1319 import isolated_compile, sdk_environment
from prepare_traversal_capacity_wp1444 import ROOT, ART, SOURCE, HEADER, digest, normalize

OUT = ART / 'wp1444-traversal-objects-v16'


def main():
    control = json.loads((ART / 'wp1444-capacity-control-v1/result.json').read_text())
    assert control['passed'] and control['controls_exact']
    assert digest(SOURCE / HEADER) == control['candidate_header_sha256']
    prior = json.loads((ART / 'wp1444-traversal-objects-v15/result.json').read_text())
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    assert not OUT.exists()
    OUT.mkdir()
    units = list(prior['units'])
    originals = {u['target']: u for u in base['units']}
    for row in control['units']:
        target = row['target']
        unit = originals[target]
        command = isolated_compile(unit['compile_command'], OUT / Path(target).name)
        original = normalize(command[command.index('-c') + 1])
        source = SOURCE / original.relative_to(ROOT)
        assert source.is_file()
        command[command.index('-c') + 1] = str(source)
        command[1:1] = ['-I', str(SOURCE)]
        run = subprocess.run(command, cwd=unit['build'], env=sdk_environment(command),
                             capture_output=True, text=True)
        (OUT / (Path(target).name + '.log')).write_text(run.stdout + run.stderr)
        print(Path(target).name, run.returncode, run.stdout[-1000:], run.stderr[-1000:], flush=True)
        run.check_returncode()
        output = Path(command[command.index('-o') + 1])
        units.append(dict(target=target, command=command, source=str(source), source_sha256=digest(source),
                          object=str(output), object_sha256=digest(output), passed=True))
    assert len(units) == len({u['target'] for u in units}) == 30
    for unit in units:
        assert digest(unit['source']) == unit['source_sha256']
        assert digest(unit['object']) == unit['object_sha256']
    (OUT / 'result.json').write_text(json.dumps(dict(passed=True, units=units,
        recompiled_units=4, retained_units=26, layout_consumers=[u['target'] for u in control['units']],
        exact_control=str(ART / 'wp1444-capacity-control-v1/result.json'), rpcs3_run=False), indent=2) + '\n')


if __name__ == '__main__':
    main()
