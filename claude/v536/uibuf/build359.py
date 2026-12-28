"""Component 359, components/myguiplatform/myguirendermanager.cpp: UI batches keep only the vertices they draw (v5.36, 2026-12-22).

    python3 -B claude/v536/uibuf/build359.py NAME          (WSL, about 1 minute)
    python3 -B claude/v536/uibuf/build359.py --dump FILE   (the changed source)

MyGUI reserves for every item as many vertices as it could ever draw: 96 for an image, 192 and more for a text. The arrays
were made that large, so the item grid of the inventory window held 6.8 MB of vertices (RPCS3 run pack-3, UI_BUFFERS line)
and drew a few per cent of them. RenderItem::renderToTarget locks its buffer, lets every item write its vertices one after
the other, unlocks and draws at once with the number written. lock() now hands out one shared scratch buffer, and
doRender() copies the vertices drawn into an array of that size. Destroying a buffer no longer searches a list of all.
Switch file USRDIR/config/ui-buffers-original: as before.

Reproduces the chain behind 5.35's member first (claude/v505/gui/build_gui.py): b8ec0858 -> 8effdf6a -> e45e137a.
"""
import json
import subprocess
import sys
import tempfile
from difflib import unified_diff
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
GUI = ROOT / 'claude/v505/gui'
sys.path[:0] = [str(GUI)]
import build_gui as gui   # noqa: E402
from build_gui import DIAG, INDEX, MEMBER, SOURCE, V394, V408, digest, ui   # noqa: E402

CURRENT = GUI / 'current.cpp'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


def edited(text):
    text = once(text, """    class OSGVertexBuffer : public MyGUI::IVertexBuffer
    {
""", """#if defined(__PSL1GHT__)
    // Claude v5.36: the vertices of the batch being filled. MyGUI fills one batch at a time and draws it at once.
    struct UiScratch
    {
        static constexpr std::size_t Kept = 1360; // just under 32 KiB stay for good
        MyGUI::Vertex* data = nullptr;
        std::size_t size = 0;
        const void* owner = nullptr; // filled and not drawn yet
        unsigned quiet = 0;
        const bool original = [] {
            std::FILE* const file
                = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/ui-buffers-original", "rb");
            if (file != nullptr)
                std::fclose(file);
            return file != nullptr;
        }();

        void release()
        {
            ::operator delete(data);
            data = nullptr;
            size = 0;
        }

        MyGUI::Vertex* take(const void* buffer, std::size_t count)
        {
            if (count > Kept)
                quiet = 0;
            owner = nullptr;
            if (count > size)
            {
                const std::size_t wanted = std::max(count, Kept);
                release();
                data = static_cast<MyGUI::Vertex*>(::operator new(wanted * sizeof(MyGUI::Vertex)));
                size = wanted;
            }
            owner = buffer;
            return data;
        }

        void endFrame()
        {
            if (size > Kept && ++quiet > 8)
                release();
        }
    };

    static UiScratch& uiScratch()
    {
        static UiScratch scratch;
        return scratch;
    }
#endif

    class OSGVertexBuffer : public MyGUI::IVertexBuffer
    {
""")
    text = once(text, """        virtual ~OSGVertexBuffer()
        {
#if defined(__PSL1GHT__)
            std::erase(sBuffers, this);
#endif
        }
#if defined(__PSL1GHT__)
        static inline std::vector<OSGVertexBuffer*> sBuffers;
""", """        virtual ~OSGVertexBuffer()
        {
#if defined(__PSL1GHT__)
            if (uiScratch().owner == this)
                uiScratch().owner = nullptr;
            sBuffers.back()->mSlot = mSlot;
            sBuffers[mSlot] = sBuffers.back();
            sBuffers.pop_back();
#endif
        }
#if defined(__PSL1GHT__)
        std::size_t mSlot = 0; // where sBuffers holds this one
        void keepDrawn(std::size_t count);
        static inline std::vector<OSGVertexBuffer*> sBuffers;
""")
    text = once(text, """#if defined(__PSL1GHT__)
        sBuffers.push_back(this);
#endif
""", """#if defined(__PSL1GHT__)
        mSlot = sBuffers.size();
        sBuffers.push_back(this);
#endif
""")
    text = once(text, """            mCurrentBuffer = (mCurrentBuffer + 1) % sBufferCount;
            mUsed = false;
        }
        osg::UByteArray* array = mVertexArray[mCurrentBuffer];
""", """            mCurrentBuffer = (mCurrentBuffer + 1) % sBufferCount;
            mUsed = false;
        }
#if defined(__PSL1GHT__)
        if (!uiScratch().original)
            return uiScratch().take(this, mNeedVertexCount);
#endif
        osg::UByteArray* array = mVertexArray[mCurrentBuffer];
""")
    text = once(text, """    void OSGVertexBuffer::unlock()
    {
        mVertexArray[mCurrentBuffer]->dirty();
""", """#if defined(__PSL1GHT__)
    void OSGVertexBuffer::keepDrawn(std::size_t count)
    {
        UiScratch& scratch = uiScratch();
        if (scratch.owner != this)
            return; // unchanged since it was drawn last
        scratch.owner = nullptr;
        OpenMWPS3::Memory::CriticalBufferScope uiBuffers;
        const auto* const first = reinterpret_cast<const GLubyte*>(scratch.data);
        const std::size_t bytes = count * sizeof(MyGUI::Vertex);
        osg::ref_ptr<osg::UByteArray>& array = mVertexArray[mCurrentBuffer];
        if (!array)
            array = new osg::UByteArray(first, first + bytes);
        else if (array->capacity() > 2 * bytes + 1024)
            std::vector<GLubyte>(first, first + bytes).swap(array->asVector());
        else
            array->asVector().assign(first, first + bytes);
        array->dirty();
    }
#endif

    void OSGVertexBuffer::unlock()
    {
#if defined(__PSL1GHT__)
        if (!uiScratch().original)
            return; // doRender() follows with the number of vertices written, unless there are none
#endif
        mVertexArray[mCurrentBuffer]->dirty();
""")
    text = once(text, """        Drawable::Batch batch;
        batch.mVertexCount = count;
""", """#if defined(__PSL1GHT__)
        static_cast<OSGVertexBuffer*>(buffer)->keepDrawn(count);
#endif
        Drawable::Batch batch;
        batch.mVertexCount = count;
""")
    text = once(text, """        OSGVertexBuffer::reportStorage();
""", """        uiScratch().endFrame();
        OSGVertexBuffer::reportStorage();
""")
    return text


def main():
    before = CURRENT.read_text(encoding='utf-8')
    after = edited(before)
    if sys.argv[1] == '--dump':
        Path(sys.argv[2]).write_text(after, encoding='utf-8', newline='\n')
        return
    out = DIAG / sys.argv[1]
    assert not out.exists(), out
    row = gui.unit()
    gui.ui.reconstruct(row)
    recipe = dict(command=row['command'], dependency_sha256=row['dependency_sha256'])
    out.mkdir()
    change = out / 'ui-buffers.patch'
    change.write_text(''.join(unified_diff(before.splitlines(True), after.splitlines(True), 'a/' + SOURCE, 'b/' + SOURCE)),
                      encoding='utf-8', newline='\n')
    gui.build_unit(SOURCE, change, ui.VIEW, recipe, ui.RECIPE, 'libcomponents.a', 185, INDEX, gui.CONTROL, out,
                   prior_patches=[(V394[0], str(V394[1]), V394[2]), (V408[0], str(V408[1]), V408[2])],
                   followup_stage='v408')
    receipt = out / 'native-build.json'
    result = json.loads(receipt.read_bytes())
    member, = result['members']
    assert member['before_sha256'] == V408[2] and member['member_index'] == INDEX and member['member'] == MEMBER, member
    result.update(patch='ui-buffers.patch', description='UI batches keep only the vertices they draw')
    receipt.write_text(json.dumps(result, indent=2) + '\n')
    (out / 'myguirendermanager.cpp').write_text(after, encoding='utf-8', newline='\n')
    print(sys.argv[1], member['before_sha256'][:12], '->', member['after_sha256'], digest(out / MEMBER) == member['after_sha256'])


if __name__ == '__main__':
    main()
