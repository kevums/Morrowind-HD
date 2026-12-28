"""Add bounded cache/heap observations to an immutable traversal source copy."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT = ART / 'wp1444-traversal-source-v6'


def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v5', OUT)
    originals = {}

    def read(name):
        destination = OUT / name
        if not destination.exists():
            shutil.copyfile(ENGINE / name, destination)
        originals[name] = destination.read_text()
        return originals[name]

    name = 'components/resource/resourcesystem.cpp'
    s = read(name).replace('#include <algorithm>', '#include <algorithm>\n#include <chrono>\n#include <cstdio>\n#include <malloc.h>\n#include <osg/Stats>')
    old = '''        for (std::vector<BaseResourceManager*>::iterator it = mResourceManagers.begin(); it != mResourceManagers.end();
             ++it)
            (*it)->updateCache(referenceTime);'''
    new = '''#if defined(__PSL1GHT__)
        // Wall time also exposes a stuck/reset reference clock. This census does
        // not clear live keys or alter cache lifetimes.
        static auto next = std::chrono::steady_clock::now();
        const auto now = std::chrono::steady_clock::now();
        const bool census = now >= next;
        if (census) next = now + std::chrono::seconds(10);
        osg::ref_ptr<osg::Stats> stats = census ? new osg::Stats("PS3 resource census") : nullptr;
        unsigned index = 0;
        for (auto* manager : mResourceManagers)
        {
            const auto before = census ? mallinfo().uordblks : 0;
            manager->updateCache(referenceTime);
            if (census)
            {
                const auto heap = mallinfo();
                std::printf("OPENMW_PS3_WP1444_CACHE manager=%u time=%.3f allocated=%llu free=%llu delta=%lld\\n",
                    index, referenceTime, static_cast<unsigned long long>(heap.uordblks),
                    static_cast<unsigned long long>(heap.fordblks),
                    static_cast<long long>(heap.uordblks) - static_cast<long long>(before));
                manager->reportStats(0, stats);
            }
            ++index;
        }
        if (census)
            for (const auto& [key, value] : stats->getAttributeMap(0))
                std::printf("OPENMW_PS3_WP1444_CACHE_STAT time=%.3f key=[%s] value=%.0f\\n",
                    referenceTime, key.c_str(), value);
#else
''' + old + '''
#endif'''
    assert s.count(old) == 1
    (OUT / name).write_text(s.replace(old, new))

    name = 'components/resource/imagemanager.cpp'
    s = read(name).replace('#include <cassert>', '#include <cassert>\n#include <osg/Stats>')
    old = '        Resource::reportStats("Image", frameNumber, mCache->getStats(), *stats);'
    new = old + '''
#if defined(__PSL1GHT__)
        std::size_t bytes = 0, unusedBytes = 0, unused = 0;
        mCache->call([&](const auto&, osg::Object* object) {
            if (const auto* image = dynamic_cast<const osg::Image*>(object))
            {
                const auto size = image->getTotalSizeInBytesIncludingMipmaps();
                bytes += size;
                if (image->referenceCount() == 1) { unusedBytes += size; ++unused; }
            }
        });
        stats->setAttribute(frameNumber, "Image Bytes", static_cast<double>(bytes));
        stats->setAttribute(frameNumber, "Image Unused Bytes", static_cast<double>(unusedBytes));
        stats->setAttribute(frameNumber, "Image Unused", static_cast<double>(unused));
#endif'''
    assert s.count(old) == 1
    (OUT / name).write_text(s.replace(old, new))
    (OUT / 'wp1444-census-source.json').write_text(json.dumps({name: {
        'before_sha256': hashlib.sha256(old.encode()).hexdigest(),
        'after_sha256': hashlib.sha256((OUT / name).read_bytes()).hexdigest()}
        for name, old in originals.items()}, indent=2) + '\n')


if __name__ == '__main__':
    main()
