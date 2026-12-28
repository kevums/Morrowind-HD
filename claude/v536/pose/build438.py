"""Component member 438 (OsgNativeResourceSink.cpp) for 5.36, on Codex's splitscreen-sink-526-pack-a (5.35's). WSL:

    python3 -B claude/v536/pose/build438.py NAME

Codex's own recipe (splitscreen/perf/pack/sink.py) with his source as the control: his object must come back first."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent / 'keys'), str(HERE.parent / 'build'), str(WORK / 'splitscreen/perf/pack'),
                str(WORK / 'openmw-ps3/tools')]
import build_native_texture_destination as driver
import edits
from build import publish
import sink as codex

BASE = codex.DIAG / codex.name('a')


def main(name):
    row, = json.loads((BASE / 'native-build.json').read_bytes())['members']
    old = (BASE / codex.SOURCE).read_bytes().decode()
    new = edits.sink(old)
    with TemporaryDirectory(prefix='pose-sink-') as tmp:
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
            count = driver.compile_unit(unit, work / 'include', overlay, [Path.home() / '.cache/openmw-ps3/renderer-headers-v391'],
                                        obj, verify_object=False)
            assert count == row['dependency_count'], count
            return codex.digest(obj)

        assert compile_source(old.encode()) == row['after_sha256'], 'the linked sink did not come back'
        print('reproduced', row['after_sha256'], flush=True)
        after = compile_source(new.encode())
        publish(name, 438, codex.MEMBER, row['after_sha256'], obj, after, {codex.SOURCE: new}, edits.SINK)


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
