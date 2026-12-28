"""Game member 224, mwsound/openaloutput.cpp: plain WAV files with a text tag skip FFmpeg too (v5.36, 2026-12-22).

    python3 -B claude/v536/sound/build224.py NAME          (WSL, about 1 minute)

Only the header platform/ps3/audio/PcmWaveEffect.hpp differs (the copy beside this file). The final 5.02 source must give
5.35's object first. Staging as in claude/v494/oal/build_oal_v494.py. Same samples for every file (test.py), so there is
no switch file.
"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path[:0] = [str(WORK / 'claude/v494/oal'), str(WORK / 'openmw-ps3/tools')]
import build_oal_v494 as old      # noqa: E402

PARENT = old.DIAG / 'psreal-streams-v502-b'
SHIPPED = '8eb390da51547bb132ec02fd3f764c66a51f508da82092d0d3cb31db61537ea9'
MEMBER = 'openaloutput.cpp.obj'


def main(name):
    out = old.DIAG / name
    assert not out.exists(), out
    recipe = next(row for row in json.loads(old.RECIPE.read_bytes())['units'] if row['source'].endswith('/' + old.SOURCE))
    common = json.loads((old.CACHE / '233/mapping.json').read_bytes())
    original = recipe['command']
    sdk = Path(original[0]).parent.parent.parent
    mapped = json.loads((old.DIAG / 'v412-mapped-pcm-wave-effects/native-build.json').read_bytes())
    with TemporaryDirectory(dir=old.CACHE, prefix='claude-sound-') as work:
        view = Path(work)

        def staged(path):
            path = Path(path)
            return view / path.relative_to(path.anchor) if path.is_absolute() and not path.is_relative_to(sdk) else path

        forced = [original[i + 1] for i, option in enumerate(original) if option == '-include']
        for path in dict.fromkeys([*recipe['dependency_paths'], *forced, recipe['source']]):
            target = staged(path)
            if target != Path(path):
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(old.input_file(path, common), target)
        source = staged(recipe['source'])

        def include_path(path):
            for checkout in ([old.ROOT / path.removeprefix(old.ORIGINAL_REPO)] if path.startswith(old.ORIGINAL_REPO) else
                             [old.ROOT / path.split('/repo-link/', 1)[1]] if '/repo-link/' in path else []):
                if checkout.exists():
                    return checkout
            return staged(path)

        header_root = view / 'headers'
        flags = ['-I', header_root, '-iquote', old.input_file(recipe['source'], common).parent]
        tokens = iter(original[1:])
        for token in tokens:
            if token in ('-MT', '-MF', '-o', '-c'):
                next(tokens)
            elif token in ('-I', '-iquote', '-isystem', '-include'):
                flags.extend((token, include_path(next(tokens))))
            elif token.startswith('-I'):
                flags.append(f'-I{include_path(token[2:])}')
            else:
                flags.append(token)
        for header in (old.HEADER, old.MAPPED_HEADER):
            target = header_root / header
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old.ROOT / header, target)
        assert old.digest(header_root / old.MAPPED_HEADER) == mapped['added_headers'][old.MAPPED_HEADER]
        old.apply_native_patch(header_root, header_root / old.MAPPED_HEADER, old.MEDIUM_PATCH)
        text = (PARENT / 'openaloutput-v502.cpp').read_text()
        source.write_bytes(text.encode())

        def build(obj):
            command = [original[0], *flags, f'-fmacro-prefix-map={view}/=/',
                       f'-fmacro-prefix-map={old.ROOT}/={old.ORIGINAL_REPO}', '-MF', view / 'x.d', '-c', source, '-o', obj]
            run = subprocess.run(command, cwd=view, env=old.sdk_environment(command), stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT)
            if run.returncode:
                raise SystemExit('\n'.join(l for l in run.stdout.decode(errors='replace').splitlines() if 'error' in l)[:3000])
            return old.digest(obj), run.stdout.decode(errors='replace')

        got, _ = build(view / 'control.obj')
        assert got == SHIPPED, got
        print("reproduces 5.35's member 224", got, flush=True)
        shutil.copyfile(HERE / 'PcmWaveEffect.hpp', header_root / old.HEADER)
        after, log = build(view / 'candidate.obj')
        assert not [l for l in log.splitlines() if 'warning' in l and 'PcmWaveEffect' in l], log[-3000:]
        out.mkdir()
        shutil.copyfile(view / 'candidate.obj', out / MEMBER)
        shutil.copyfile(source, out / 'openaloutput.cpp')
        shutil.copyfile(HERE / 'PcmWaveEffect.hpp', out / 'PcmWaveEffect.hpp')
        receipt = dict(command_index=162, parent_receipt_sha256=old.digest(PARENT / 'native-build.json'), linked=False,
                       members=[dict(member=MEMBER, member_index=224, before_sha256=SHIPPED, after_sha256=after,
                                     object_path=MEMBER)],
                       added_headers={old.HEADER: old.digest(HERE / 'PcmWaveEffect.hpp')},
                       description='WAV files with further chunks around plain 16-bit samples skip the codec')
        (out / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
        print(name, after, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
