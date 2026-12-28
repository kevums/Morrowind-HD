"""WSL: python3 -B claude/v536/helm/test.py   the switch on = 5.34, off = 5.35; then Codex's own fixture on the new header."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2] / 'splitscreen/perf/lab'
sys.path[:0] = [str(HERE), str(LAB)]
import edits

with TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / 'new.hpp').write_text(edits.HEADER.read_text())
    for name, path in (('Old534', LAB / 'helm/HelmInput.hpp'), ('Old535', edits.OLD)):
        text = path.read_text()
        assert text.count('namespace OpenMWPS3::HelmInput') == 1
        (tmp / (name.lower() + '.hpp')).write_text(text.replace('namespace OpenMWPS3::HelmInput', 'namespace ' + name))
    switch = tmp / 'switch'
    build = ['g++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror', f'-DOPENMW_PS3_HELM_ORIGINAL="{switch}"', '-I', str(tmp)]
    subprocess.run([*build, str(HERE / 'test.cpp'), '-o', str(tmp / 'test')], check=True)
    subprocess.run([tmp / 'test'], check=True)
    switch.write_text('')
    subprocess.run([tmp / 'test', 'on'], check=True)
    switch.unlink()
    from tide535 import INPUT, control, once
    body = edits.control(control(INPUT.read_text()))
    block = body[body.index('        using HelmButton'):body.index('        if (!factoryNav || watercraftPilot')]
    (tmp / 'Helm.hpp').write_text(edits.HEADER.read_text())
    source = once((LAB / 'tide535/fixture.cpp.in').read_text(), '// ROUTE', block)
    subprocess.run([*build[:-1], str(tmp), '-Wno-unused-parameter', '-x', 'c++', '-', '-o', str(tmp / 'pilot')], input=source.encode(), check=True)
    subprocess.run([tmp / 'pilot'], check=True)
