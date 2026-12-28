#include "platform/ps3/renderer/NativeUiCursorImage.hpp"
#include <cassert>

using namespace OpenMWPS3::Renderer;

int main()
{
    const auto sample = [](int x, int y) { return 0xff000000U | (y * 2 + x + 1); };
    assert(!registerNativeUiCursorImage("invalid", 129, 2, 0, 0, 0, 2, 2, sample));
    assert(registerNativeUiCursorImage("arrow", 2, 2, 1, 0, 0, 2, 2, sample));
    selectNativeUiCursorImage("arrow");
    const auto* arrow = nativeUiCursorImageStorage();
    assert(arrow && arrow->hotspotX == 1 && arrow->width == 2);
    assert((arrow->pixels == std::vector<std::uint32_t>{0xff000001, 0xff000002, 0xff000003, 0xff000004}));
    assert(registerNativeUiCursorImage("vresize", 2, 2, 0, 1, 90, 2, 2, sample));
    selectNativeUiCursorImage("vresize");
    assert((nativeUiCursorImageStorage()->pixels == std::vector<std::uint32_t>{0xff000002, 0xff000004, 0xff000001, 0xff000003}));
    selectNativeUiCursorImage("missing");
    assert(nativeUiCursorImageStorage() == arrow);
    assert(registerNativeUiCursorImage("diagonal", 4, 4, 2, 2, 45, 2, 2, sample));
    selectNativeUiCursorImage("diagonal");
    assert(nativeUiCursorImageStorage()->pixels[0] == 0); // rotated corners stay transparent
    assert(nativeUiCursorImageStorage()->pixels[5] != 0);
    selectNativeUiCursorImage("arrow");
    assert(nativeUiCursorImageStorage() == arrow); // registration never invalidates selected pixels
}
