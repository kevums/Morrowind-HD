"""Partition persistent startup owners and actual streaming allocation costs."""
from pathlib import Path
import json
import hashlib
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-traversal-source-v7'


def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v6', OUT)
    checkpoint = '''
#if defined(__PSL1GHT__)
        const auto ps3Owners = [](const char* stage) {
            const auto heap = mallinfo();
            std::printf("OPENMW_PS3_WP1444_OWNER stage=%s allocated=%llu free=%llu arena=%llu\\n",
                stage, static_cast<unsigned long long>(heap.uordblks),
                static_cast<unsigned long long>(heap.fordblks), static_cast<unsigned long long>(heap.arena));
        };
#endif
'''
    name = 'apps/openmw/engine.cpp'
    p = OUT / name
    s = p.read_text().replace('#include <cerrno>', '#include <cerrno>\n#include <malloc.h>')
    needle = '    mWorld->init(mMaxRecastLogLevel, mViewer, std::move(rootNode), mWorkQueue.get(), *mUnrefQueue);'
    assert s.count(needle) == 1
    s = s.replace(needle, checkpoint + '\n#if defined(__PSL1GHT__)\n    ps3Owners("world_init_before");\n#endif\n' + needle)
    for needle, tag in [
        (needle, 'world_init_after'),
        ('    mWorld->setupPlayer();', 'setup_player_after'),
        ('    mWindowManager->initUI();', 'init_ui_after'),
        ('    mLuaManager->initPostLoad();', 'lua_postload_after')]:
        assert s.count(needle) == 1
        s = s.replace(needle, needle + f'\n#if defined(__PSL1GHT__)\n    ps3Owners("{tag}");\n#endif')
    p.write_text(s)
    name = 'apps/openmw/mwgui/windowmanagerimp.cpp'
    p = OUT / name
    s = p.read_text()
    s = '#include <malloc.h>\n#include <cstdio>\n' + s
    a = s.index('    void WindowManager::initUI()')
    b = s.index('\n    void WindowManager::', a + 10)
    part = s[a:b]
    part = part.replace('    {\n', '    {\n' + checkpoint, 1)
    part = re.sub(r'(?m)^(        (?:auto \w+|m\w+) = std::make_unique<([^>]+)>\()',
        lambda m: '#if defined(__PSL1GHT__)\n        ps3Owners("ui_before_' + m[2] + '");\n#endif\n' + m[1], part)
    s = s[:a] + part + s[b:]
    p.write_text(s)
    name = 'apps/openmw/mwworld/scene.cpp'
    p = OUT / name
    s = p.read_text()
    needle = '            ++attempted;\n            try'
    assert s.count(needle) == 1
    s = s.replace(needle, '            const auto allocationBefore = mallinfo().uordblks;\n' + needle)
    needle = '            const auto microseconds = std::chrono::duration_cast<std::chrono::microseconds>('
    assert s.count(needle) == 1
    s = s.replace(needle, '''            const auto allocationAfter = mallinfo().uordblks;
            static unsigned costlyAllocations = 0;
            if (allocationAfter > allocationBefore + 65536 && costlyAllocations < 64)
            {
                ++costlyAllocations;
                const auto model = getModel(reference.mPtr);
                std::printf("OPENMW_PS3_WP1444_INSERT_COST sample=%u model=[%s] type=%u visual=%u promotion=%u delta=%lld allocated=%llu\\n",
                    costlyAllocations, model.value().c_str(), static_cast<unsigned>(reference.mPtr.getType()),
                    unsigned(visualOnly), unsigned(candidate.promotion),
                    static_cast<long long>(allocationAfter) - static_cast<long long>(allocationBefore),
                    static_cast<unsigned long long>(allocationAfter));
            }
''' + needle)
    p.write_text(s)
    manifest = OUT / 'wp1444-source.json'
    tracked = json.loads(manifest.read_text())
    tracked['apps/openmw/mwgui/windowmanagerimp.cpp'] = ''
    manifest.write_text(json.dumps({n: hashlib.sha256((OUT/n).read_bytes()).hexdigest()
        for n in tracked}, indent=2) + '\n')


if __name__ == '__main__':
    main()
