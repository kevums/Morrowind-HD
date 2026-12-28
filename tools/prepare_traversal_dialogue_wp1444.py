"""Release finalized PS3 dialogue staging data; preserve the gameplay list."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-traversal-source-v8'
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')

def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v7', OUT)
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    overrides = base['engine_applied_copies'] | base['retained_root_controls']
    names = ('components/esm3/loaddial.cpp', 'apps/openmw/mwscript/dialogueextensions.cpp')
    for name in names:
        original = ENGINE / name
        row = overrides.get(str(original))
        source = Path(row['path']) if row else original
        if row: assert hashlib.sha256(source.read_bytes()).hexdigest() == row['sha256']
        destination = OUT / name
        assert not destination.exists()
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    p = OUT / names[0]
    s = p.read_text()
    old = '''        mInfoOrder.removeDeleted();
        mInfoOrder.extractOrderedInfo(mInfo);'''
    assert s.count(old) == 1
    s = s.replace(old, '''#if defined(__PSL1GHT__)
        // mInfo is the runtime dialogue/journal list. InfoOrder is a loader
        // workspace; keeping its deep copy retains every response and condition
        // a second time. A repeated finalization must preserve the runtime list.
        if (mInfoOrder.getOrderedInfo().empty())
            return;
#endif
''' + old + '''
#if defined(__PSL1GHT__)
        mInfoOrder = {};
#endif''')
    p.write_text(s)
    p = OUT / names[1]
    s = p.read_text()
    needle = '                for (const auto& dialogue : dialogues)'
    assert s.count(needle) == 1
    # The FillJournal console opcode is the only runtime reader of the loader
    # workspace. Read the same finalized, deletion-filtered list as gameplay.
    for variable in ('journalInfo', 'topicInfo'):
        old = f'                        for (const auto& {variable} : dialogue.mInfoOrder.getOrderedInfo())'
        assert s.count(old) == 1
        s = s.replace(old, '#if defined(__PSL1GHT__)\n' + old.replace('dialogue.mInfoOrder.getOrderedInfo()', 'dialogue.mInfo')
            + '\n#else\n' + old + '\n#endif')
    p.write_text(s)
    manifest = OUT / 'wp1444-source.json'
    tracked = json.loads(manifest.read_text())
    tracked.update({n: '' for n in names})
    manifest.write_text(json.dumps({n: hashlib.sha256((OUT/n).read_bytes()).hexdigest()
        for n in tracked}, indent=2) + '\n')

if __name__ == '__main__': main()
