"""Game member 174, mwlua/vfsbindings.cpp: reading a whole file for a script takes one block of its size (v5.36).

    python3 -B claude/v536/vfs/build174.py NAME          (WSL, about 1 minute)

The member was never replaced before. Its compile was not recorded either, but the flags of corebindings.cpp (member 183,
same folder and target) give the shipped object byte for byte. Same results for scripts, so there is no switch file.
"""
import json
import os
import shutil
import sys
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'build'))
import trees

IDENTITY = '065d588319ac236faea8ef504dfa6e1690eadf63e63b3c7cd246ede2bca81d1f'
SHIPPED = '33fde0af7c2a9e4e122ffa0a42b6a59912825b0e661d2a983f9bc69ebf8f93bd'
MEMBER = 'vfsbindings.cpp.obj'


def text():
    source = (trees.ROOT / 'upstream/openmw/apps/openmw/mwlua/vfsbindings.cpp').read_bytes().replace(b'\r\n', b'\n').decode()
    start = source.index('        sol::object readFile(lua_State* lua, FileHandle& file)\n')
    end = source.index('        sol::object readLineFromFile(', start)
    return source, source[:start] + (HERE / 'read.inc').read_text() + '\n' + source[end:]


def main(name):
    out = trees.DIAG / name
    assert not out.exists(), out
    old, new = text()
    folder, source, flags, env, _, _ = trees.tree(183)
    target = source.parent / 'vfsbindings.cpp'
    header = source.parent / 'vfsbindings.hpp'
    header.write_bytes((trees.ROOT / 'upstream/openmw/apps/openmw/mwlua/vfsbindings.hpp').read_bytes().replace(b'\r\n', b'\n'))
    extra = ['-idirafter', str(trees.ROOT / 'upstream/openmw')]
    obj = folder / 'vfs.obj'
    target.write_text(old, newline='\n')
    assert trees.compile_one(folder, flags, env, target, obj, extra) == SHIPPED, 'the shipped object did not come back'
    target.write_text(new, newline='\n')
    after = trees.compile_one(folder, flags, env, target, obj, extra)
    pending = trees.DIAG / ('.' + name)
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    shutil.copyfile(obj, pending / MEMBER)
    (pending / 'vfsbindings.cpp').write_text(new, newline='\n')
    row = dict(command_index=162, member=MEMBER, member_index=174, object_path=MEMBER, before_sha256=SHIPPED, after_sha256=after)
    receipt = dict(command_index=162, parent_identity_sha256=IDENTITY, members=[row], control_reproduced=SHIPPED,
                   source_sha256=sha256(new.encode()).hexdigest(), description=__doc__.split('\n')[0], linked=False)
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('built', name, after, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
