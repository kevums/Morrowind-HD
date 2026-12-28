"""Component members 438 (resource sink) and 436 (shader sink) with the small-map fix. WSL:

    python3 -B claude/v537/map/build_sinks.py 438 NAME      on top of the text of claude-pose-sink-v536-b (5.36's)
    python3 -B claude/v537/map/build_sinks.py 436 NAME      on top of the text of v3.91's renderer update (shipped since)

Each compiles the unchanged text first; the shipped object must come back."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
OLD = WORK / 'claude/v536'
sys.path[:0] = [str(HERE), str(OLD / 'keys'), str(OLD / 'build'), str(WORK / 'splitscreen/perf/pack'), str(WORK / 'openmw-ps3/tools')]
import build_renderer_cpu_update_wp1711 as cpu
import edits
from build import publish

DIAG = WORK / 'openmw-ps3/artifacts/diagnostics'
HEADERS = [Path.home() / '.cache/openmw-ps3/renderer-headers-v391']


def resource_sink(name):
    import build_native_texture_destination as driver
    import sink as codex
    base = DIAG / 'claude-pose-sink-v536-b'
    row, = json.loads((base / 'native-build.json').read_bytes())['members']
    first, = json.loads((codex.DIAG / codex.name('a') / 'native-build.json').read_bytes())['members']
    old = (base / codex.SOURCE).read_bytes().decode()
    new = edits.resource_sink(old)
    with TemporaryDirectory(prefix='map-sink-') as tmp:
        work = Path(tmp)
        overlay = work / 'overlay'
        unit, _ = driver.prepare_sink(overlay)
        deps = unit['actual_dependency_sha256']
        for header, expected in codex.HEADERS.items():
            rel = Path('platform/ps3/renderer') / header
            shutil.copyfile(codex.ROOT / rel, overlay / rel)
            assert codex.digest(overlay / rel) == expected, header
            deps[str(codex.ROOT / rel)] = expected
        obj = work / codex.MEMBER

        def compile_source(code):
            (overlay / driver.SINK).write_bytes(code)
            deps[unit['source']] = sha256(code).hexdigest()
            count = driver.compile_unit(unit, work / 'include', overlay, HEADERS, obj, verify_object=False)
            assert count == first['dependency_count'], count
            return codex.digest(obj)

        assert compile_source(old.encode()) == row['after_sha256'], 'the linked sink did not come back'
        print('reproduced', row['after_sha256'], flush=True)
        after = compile_source(new.encode())
        # Published against 5.35's object: this unit takes the place of claude-pose-sink-v536-b in a link.
        publish(name, 438, codex.MEMBER, row['before_sha256'], obj, after, {codex.SOURCE: new}, edits.SINK438)


def shader_sink(name):
    label, member = 'glow-lookup-bucket', 'OsgFiniteShaderSink.cpp.obj'
    version, pin = cpu.NATIVE[label]
    native = json.loads(cpu.checked(DIAG / f'wp1711-{label}-native-{version}/result.json', pin))
    unit, = (u for u in native['units'] if u['mode'] == 'candidate')
    source = Path('platform/ps3/osg/OsgFiniteShaderSink.cpp')
    shipped = DIAG / 'wp1711-renderer-cpu-combined/source'
    old = (shipped / source).read_bytes()
    with TemporaryDirectory(prefix='map-shader-sink-') as tmp:
        work = Path(tmp)
        overlay = work / 'overlay'
        shutil.copytree(shipped, overlay)
        obj = work / member

        def compile_source(code):
            (overlay / source).write_bytes(code)
            unit['actual_dependency_sha256'][unit['source']] = sha256(code).hexdigest()
            print('dependencies', cpu.compile_unit(unit, work / 'include', overlay, HEADERS, obj, verify_object=False), flush=True)
            return sha256(obj.read_bytes()).hexdigest()

        assert compile_source(old) == unit['object_sha256'], 'the linked shader sink did not come back'
        print('reproduced', unit['object_sha256'], flush=True)
        new = edits.shader_sink(old.decode().replace('\r\n', '\n'))
        after = compile_source(new.encode())
        publish(name, 436, member, unit['object_sha256'], obj, after, {source.name: new}, edits.SINK436)


if __name__ == '__main__':
    assert __debug__
    {'438': resource_sink, '436': shader_sink}[sys.argv[1]](sys.argv[2])
