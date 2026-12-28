"""Release detached UI vertex buffers and measure their actual retained storage."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-traversal-source-v14'


def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v13', OUT)
    name = 'components/myguiplatform/myguirendermanager.cpp'
    p = OUT / name
    s = p.read_text().replace('#include <MyGUI_Timer.h>',
        '#include <MyGUI_Timer.h>\n#include <algorithm>\n#include <chrono>\n#include <cstdio>')
    marker = '        virtual ~OSGVertexBuffer() {}'
    assert s.count(marker) == 1
    s = s.replace(marker, '''        virtual ~OSGVertexBuffer()
        {
#if defined(__PSL1GHT__)
            std::erase(sBuffers, this);
#endif
        }
#if defined(__PSL1GHT__)
        static inline std::vector<OSGVertexBuffer*> sBuffers;
        static inline std::size_t sReleasedBytes = 0;
        static void reportStorage()
        {
            static auto next = std::chrono::steady_clock::now();
            const auto now = std::chrono::steady_clock::now();
            if (now < next) return;
            next = now + std::chrono::seconds(10);
            std::size_t bytes = 0, emptyBytes = 0, arrays = 0, required = 0;
            for (const auto* buffer : sBuffers)
            {
                required += buffer->mNeedVertexCount * sizeof(MyGUI::Vertex);
                for (const auto& array : buffer->mVertexArray)
                    if (array)
                    {
                        ++arrays;
                        bytes += array->capacity();
                        if (!buffer->mNeedVertexCount) emptyBytes += array->capacity();
                    }
            }
            std::printf("OPENMW_PS3_WP1444_UI_BUFFERS buffers=%llu arrays=%llu bytes=%llu required=%llu empty_bytes=%llu released=%llu\\n",
                static_cast<unsigned long long>(sBuffers.size()), static_cast<unsigned long long>(arrays),
                static_cast<unsigned long long>(bytes), static_cast<unsigned long long>(required),
                static_cast<unsigned long long>(emptyBytes), static_cast<unsigned long long>(sReleasedBytes));
        }
#endif''')
    marker = '''        , mUsed(false)
    {
    }'''
    assert s.count(marker) == 1
    s = s.replace(marker, '''        , mUsed(false)
    {
#if defined(__PSL1GHT__)
        sBuffers.push_back(this);
#endif
    }''')
    marker = '        mNeedVertexCount = count;'
    assert s.count(marker) == 1
    s = s.replace(marker, marker + '''
#if defined(__PSL1GHT__)
        // MyGUI marks the RenderItem dirty when its last item is detached.
        // A future attach calls lock() before drawing, so this empty storage
        // need not survive closing a window. Existing frame batches retain
        // their own ref_ptrs until they have finished rendering.
        if (count == 0)
        {
            for (unsigned i = 0; i < sBufferCount; ++i)
            {
                if (mVertexArray[i]) sReleasedBytes += mVertexArray[i]->capacity();
                mVertexArray[i] = nullptr;
                mBuffer[i] = nullptr;
            }
            mCurrentBuffer = 0;
            mUsed = false;
        }
#endif''')
    marker = '''    MyGUI::Vertex* OSGVertexBuffer::lock()
    {'''
    assert s.count(marker) == 1
    s = s.replace(marker, marker + '''
        if (mNeedVertexCount == 0)
            return nullptr;''')
    marker = '    void RenderManager::end() {}'
    assert s.count(marker) == 1
    s = s.replace(marker, '''    void RenderManager::end()
    {
#if defined(__PSL1GHT__)
        OSGVertexBuffer::reportStorage();
#endif
    }''')
    p.write_text(s)
    manifest = OUT / 'wp1444-source.json'
    names = set(json.loads(manifest.read_text())) | {name}
    manifest.write_text(json.dumps({n: hashlib.sha256((OUT/n).read_bytes()).hexdigest()
        for n in sorted(names)}, indent=2) + '\n')


if __name__ == '__main__': main()
