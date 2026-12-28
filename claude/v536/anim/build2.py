"""Game member 2 (animation.cpp): 5.35's exact source plus the 5.36 changes (WSL).
Usage: python3 -B build2.py NAME [DEFINE...]

The recorded compile must first reproduce 5.35's object byte for byte. The receipt has the same form and the same
place in the chain as splitscreen-animation-strand534-a, which the new folder replaces in the link (swap:).
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
ROOT = WORK / 'openmw-ps3'
DIAG = ROOT / 'artifacts/diagnostics'
BASE = DIAG / 'splitscreen-animation-strand534-a'
CONTROL = 'd0787c2251187ae749ae672546603145449c72b70371717bed0e5b25c079ca7f'
CACHE = Path('/home/kevums/.cache/openmw-ps3/claude-v536')
sys.path[:0] = [str(WORK / 'claude/v514/animation'), str(ROOT / 'tools')]


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def once(text, old, new, count=1):
    assert text.count(old) == count, (text.count(old), old[:90])
    return text.replace(old, new)


def source():
    text = (BASE / 'animation.cpp').read_text(encoding='utf-8').replace('\r\n', '\n')
    # Both places that drop the old skeleton: setObjectRoot and the PS3 function that lets go of it early.
    old = """        mNodeMapCreated = false;
        mActiveControllers.clear();
        mAccumRoot = nullptr;
"""
    text = once(text, old, """        mNodeMapCreated = false;
        mActiveControllers.clear();
        forgetBlendedBones(mAnimBlendControllers, mBoneAnimBlendControllers);
        mAccumRoot = nullptr;
""", 2)
    anchor = '    void assignBoneBlendCallbackRecursive(MWRender::BoneAnimBlendController* controller, osg::Node* parent, bool isRoot)\n'
    parts = [(HERE / name).read_text(encoding='utf-8').replace('\r\n', '\n') for name in ('bones.inc',)]
    text = once(text, anchor, ''.join(parts) + anchor)
    text = once(text, '#include <algorithm>\n#include <iomanip>\n', '#include <algorithm>\n#include <atomic>\n#include <iomanip>\n#include <map>\n')
    # Animation files kept for the next change of view.
    anchor = '    void UpdateVfxCallback::operator()(osg::Node* node, osg::NodeVisitor* nv)\n'
    text = once(text, anchor, (HERE / 'files.inc').read_text(encoding='utf-8').replace('\r\n', '\n') + anchor)
    text = once(text, '''            osg::ref_ptr<const SceneUtil::AnimBlendRules> blendRules;
            if (mPtr.getClass().isActor())
            {
''', '''            const bool actor536 = mPtr.getClass().isActor();
            animsrc->mAnimBlendRules = ViewFiles536::get().rules(kfname, actor536, [&] {
            osg::ref_ptr<const SceneUtil::AnimBlendRules> blendRules;
            if (actor536)
            {
''')
    text = once(text, '            animsrc->mAnimBlendRules = blendRules;\n',
                '            return blendRules;\n            });\n')
    text = once(text, '''    void Animation::clearAnimSources()
    {
''', '''    void Animation::clearAnimSources()
    {
        if (!mAnimSources.empty() && mPtr == MWBase::Environment::get().getWorld()->getPlayerPtr())
            ViewFiles536::get().keepView(mAnimSources);
''')
    text = once(text, '        ps3DropFinishedEffects(); // Claude v5.14\n',
                '        ps3DropFinishedEffects(); // Claude v5.14\n        ViewFiles536::get().watch();\n')
    # Bones the player's skeleton lacks (toes): told once for each clip, not at every boarding.
    text = once(text, '''            const NodeMap& nodeMap = getNodeMap();
            AnimSource::ControllerMap pending[sNumBlendMasks];
''', '''            const NodeMap& nodeMap = getNodeMap();
            static std::atomic<std::uint64_t> toldClips { 0 };
            const std::uint64_t clipBit = std::uint64_t(1) << ((&clip - strandClips) & 63);
            const bool told = (toldClips.fetch_or(clipBit) & clipBit) != 0;
            AnimSource::ControllerMap pending[sNumBlendMasks];
''')
    return once(text, '''                if (found == nodeMap.end())
                {
                    Log(Debug::Warning) << "Warning: addAnimSource: can't find bone '" + bonename << "' in " << "Watercraft"
                                        << " (referenced by " << kfname << ")";
                    continue;
''', '''                if (found == nodeMap.end())
                {
                    if (!told)
                        Log(Debug::Warning) << "Warning: addAnimSource: can't find bone '" + bonename << "' in " << "Watercraft"
                                            << " (referenced by " << kfname << ")";
                    continue;
''')


def tree():
    import build_member as parent
    recipe = parent.recipe('mwrender', 'animation')
    view = parent.CACHE.parent / 'claude-v514-mwrender-animation'
    assert digest(view / 'original.cpp') == recipe['source_sha256']
    mapping = read(view / 'mapping.json')
    folder = CACHE / 'tree-2'
    if not (folder / 'ready').exists():
        shutil.rmtree(folder, ignore_errors=True)
        for rel in set(mapping.values()):
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(view / rel, path)
        (folder / 'ready').write_text('')
    flags = parent.replay_flags(folder, recipe['command'], mapping)
    for sub in (ROOT, ROOT / 'upstream/openmw', DIAG / 'wp1647-layer-slots-source-v2/include'):
        flags += ['-idirafter', str(sub)]
    return folder, folder / 'apps/openmw/mwrender/animation.cpp', flags, parent.sdk_environment(recipe['command'])


def compile_one(folder, flags, env, src, obj, extra=()):
    run = subprocess.run([*flags, *extra, '-c', str(src), '-o', str(obj)], cwd=folder, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode:
        lines = run.stdout.decode(errors='replace').splitlines()
        shown = [l for i, l in enumerate(lines) if any('error' in x for x in lines[max(0, i - 5):i + 1])]
        raise SystemExit('\n'.join(shown[:60] or lines[-40:]))
    return digest(obj)


if __name__ == '__main__':
    assert __debug__
    name, *defines = sys.argv[1:]
    out = DIAG / name
    assert not out.exists(), out
    folder, src, flags, env = tree()
    stamp = folder / 'control.txt'
    if not stamp.exists():
        shutil.copyfile(BASE / 'animation.cpp', src)
        got = compile_one(folder, flags, env, src, folder / 'control.obj')
        assert got == CONTROL, got
        stamp.write_text(got)
        print('control reproduces', got, flush=True)
    text = source()
    src.write_bytes(text.encode())
    after = compile_one(folder, flags, env, src, folder / 'candidate.obj', ['-D' + d for d in defines])
    pending = DIAG / ('.' + name)
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    shutil.copyfile(folder / 'candidate.obj', pending / 'animation.cpp.obj')
    shutil.copyfile(src, pending / 'animation.cpp')
    meta = read(BASE / 'native-build.json')
    assert meta['candidate_object_sha256'] == CONTROL
    meta.update(source_sha256=digest(src), candidate_object_sha256=after)
    (pending / 'native-build.json').write_text(json.dumps(meta, indent=2) + '\n')
    (pending / 'derivation.json').write_text(json.dumps(dict(
        parent=BASE.name, parent_object=CONTROL, control_reproduced=stamp.read_text(), candidate=after, defines=defines,
        note='Let go of the bones of a replaced skeleton (old-bones-kept); keep the animation files the next change of '
             'view needs, one set of blending rules for all actors (anim-files-dropped)',
        inputs={p.name: digest(p) for p in (HERE / 'bones.inc', HERE / 'files.inc', Path(__file__).resolve())}), indent=2) + '\n')
    pending.rename(out)
    print('built', name, after, flush=True)
