"""Build the two units of the key-frame reader (WSL only): python3 -B claude/v536/keys/build.py SUFFIX
claude-nif-keys-SUFFIX: component member 89, nif/data.cpp with the whole-track reader (track.py).
claude-nif-reader-SUFFIX: member 92, nif/niffile.cpp on top of the v412 unit: no checksum pass over .kf files."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'build'))
import component
import control89
import track
from trees import DIAG, compile_one, digest

V412 = DIAG / 'v412-nif-prebuffer-recovery'


def swapped(path, text, work):
    """Run work() with text in place of a file of the private tree, then put the file back."""
    before = path.read_bytes()
    path.unlink()
    path.write_bytes(text.encode())
    try:
        return work()
    finally:
        path.unlink()
        path.write_bytes(before)


def publish(name, index, member, before, obj, after, sources, note):
    out, pending = DIAG / name, DIAG / ('.' + name)
    assert not out.exists(), out
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    shutil.copyfile(obj, pending / member)
    for file, text in sources.items():
        (pending / file).write_bytes(text.encode())
    row = dict(command_index=185, member_index=index, member=member, object_path=member, before_sha256=before, after_sha256=after)
    receipt = dict(command_index=185, diagnostic=False, members=[row], control_reproduced=before, optimized_for='size',
                   source_sha256={file: sha256(text.encode()).hexdigest() for file, text in sources.items()}, note=note)
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('built', name, after, flush=True)


def keys(name):
    index, same, folder, flags, source = control89.control(size=True)
    assert same, 'the shipped object did not come back'
    header = folder / 'components/nif/nifkey.hpp'
    text = track.nifkey(header.read_bytes().decode().replace('\r\n', '\n'))
    obj = folder / 'candidate.obj'
    after = swapped(header, text, lambda: compile_one(folder, flags, os.environ, source, obj))
    publish(name, index, 'data.cpp.obj', component.members()[index][1], obj, after, {'nifkey.hpp': text},
            'a key-frame track is one read instead of two to four per key; the keys are the same bits (keys/test.py)')


def reader(name):
    folder, flags = component.view('niffile', True)
    control89.headers(folder)
    for header in (component.UPSTREAM / 'components/nif').glob('*.hpp'):   # those the recorded trees never needed
        target = folder / 'components/nif' / header.name
        if not target.exists():
            target.write_bytes(header.read_bytes().replace(b'\r\n', b'\n'))
    checksum = DIAG / 'wp1330-engine-source-v1/production/components/files/hash.hpp'   # as pinned in v412's recipe
    assert digest(checksum).startswith('4fb89af25bd59221')
    target = folder / 'components/files/hash.hpp'
    if target.exists():
        target.unlink()
    shutil.copyfile(checksum, target)
    row = json.loads((V412 / 'native-build.json').read_bytes())['members'][0]
    text = (V412 / 'niffile.cpp').read_bytes().decode()
    source = folder / 'components/nif/niffile.cpp'
    source.parent.mkdir(parents=True, exist_ok=True)
    if source.exists():
        source.unlink()
    source.write_bytes(text.encode())
    got = compile_one(folder, flags, os.environ, source, folder / 'control.obj')
    print('niffile.cpp', 'linked', row['after_sha256'][:16], 'rebuilt', got[:16], flush=True)
    assert got == row['after_sha256'] == digest(V412 / 'niffile.cpp.obj'), 'the linked object did not come back'
    new = track.niffile(text.replace('\r\n', '\n'))
    obj = folder / 'candidate.obj'
    after = swapped(source, new, lambda: compile_one(folder, flags, os.environ, source, obj))
    publish(name, row['member_index'], row['member'], got, obj, after, {'niffile.cpp': new},
            'no checksum pass over .kf files: only meshes use the checksum')


if __name__ == '__main__':
    for build, name in ((keys, 'claude-nif-keys-'), (reader, 'claude-nif-reader-')):
        if not (DIAG / (name + sys.argv[1])).exists():
            build(name + sys.argv[1])
