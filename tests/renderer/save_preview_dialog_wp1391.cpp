#include "platform/ps3/osg/SavePreviewJpeg.hpp"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <sstream>
#include <vector>

namespace OpenMWPS3::Renderer
{
    bool allowed = true;
    bool canAllocateSavePreview(const char*, unsigned) { return allowed; }
}
enum { GL_RGB, GL_UNSIGNED_BYTE };
namespace Debug { enum { Warning }; }
std::ostringstream Log(int) { return {}; }
namespace Files { std::string pathToUnicodeString(const std::filesystem::path& path) { return path.string(); } }
namespace osg
{
    bool failImage = false, failTexture = false;
    template<class T> struct ref_ptr
    {
        std::shared_ptr<T> value;
        ref_ptr(T* ptr) : value(ptr) {}
        T* operator->() { return value.get(); }
    };
    struct Image
    {
        int width = 0, height = 0;
        std::vector<unsigned char> bytes;
        void allocateImage(int w, int h, int, int, int, int)
        {
            if (failImage) throw std::bad_alloc();
            width=w; height=h; bytes.resize(std::size_t(w)*h*3);
        }
        unsigned char* data() { return bytes.data(); }
        std::size_t getTotalSizeInBytes() { return bytes.size(); }
        int s() { return width; } int t() { return height; }
    };
    struct Texture { enum { WRAP_S, WRAP_T, CLAMP_TO_EDGE, MIN_FILTER, MAG_FILTER, LINEAR }; };
    struct Texture2D
    {
        std::shared_ptr<Image> image;
        Texture2D() { if (failTexture) throw std::bad_alloc(); }
        void setImage(ref_ptr<Image> ptr) { image = ptr.value; }
        void setInternalFormat(int) {} void setWrap(int,int) {} void setFilter(int,int) {}
        void setResizeNonPowerOfTwoHint(bool) {} void setUnRefImageDataAfterApply(bool) {}
    };
}
namespace MyGUI
{
    struct FloatRect { FloatRect(float,float,float,float) {} };
}
namespace MyGUIPlatform
{
    struct OSGTexture
    {
        std::shared_ptr<osg::Texture2D> texture;
        OSGTexture(osg::ref_ptr<osg::Texture2D> ptr) : texture(ptr.value) {}
    };
}
struct Widget
{
    MyGUIPlatform::OSGTexture* bound = nullptr;
    void setRenderItemTexture(MyGUIPlatform::OSGTexture* texture) { bound = texture; }
    Widget* getSubWidgetMain() { return this; }
    void _setUVSet(MyGUI::FloatRect) {}
};
struct Profile { std::vector<char> mScreenshot; };
struct Slot { Profile mProfile; std::filesystem::path mPath = "fixture.omwsave"; };
struct Dialog
{
    std::unique_ptr<MyGUIPlatform::OSGTexture> mScreenshotTexture;
    Widget widget;
    Widget* mScreenshot = &widget;
    Slot slot;
    Slot* mCurrentSlot = &slot;
    void display()
    {
#define __PSL1GHT__ 1
#include WP1391_DIALOG_BODY
#undef __PSL1GHT__
};

int main(int argc, char** argv)
{
    assert(argc == 2);
    std::ifstream file(argv[1],std::ios::binary);
    assert(file);
    Dialog dialog;
    dialog.slot.mProfile.mScreenshot = std::vector<char>(std::istreambuf_iterator<char>(file), {});
    const auto original = dialog.slot.mProfile.mScreenshot;
    dialog.display();
    assert(dialog.widget.bound && dialog.mScreenshotTexture);
    const auto& image = dialog.mScreenshotTexture->texture->image;
    assert(image->width == 259 && image->height == 133 && image->bytes.size() == 103341);
    OpenMWPS3::Renderer::allowed = false;
    dialog.display();
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    OpenMWPS3::Renderer::allowed = true;
    osg::failImage = true;
    dialog.display();
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    osg::failImage = false; osg::failTexture = true;
    dialog.display();
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    osg::failTexture = false;
    dialog.display();
    assert(dialog.widget.bound);
    assert(dialog.slot.mProfile.mScreenshot == original && dialog.mCurrentSlot == &dialog.slot);
    dialog.slot.mProfile.mScreenshot.resize(30);
    dialog.display();
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    dialog.slot.mProfile.mScreenshot.clear();
    dialog.display();
    assert(!dialog.widget.bound && !dialog.mScreenshotTexture);
    std::puts("WP1391_ACTUAL_DIALOG_BODY_PASS oversized_jpeg_low_memory_allocation_failure_corrupt_empty_recovery");
}
