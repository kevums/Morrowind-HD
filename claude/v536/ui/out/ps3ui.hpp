#ifndef CLAUDE_V536_LUA_UI
#define CLAUDE_V536_LUA_UI

// Claude 2026-12-22 (v5.36): cheaper layout, property reading and events for the windows that scripts build.
//
// Layout. Upstream lays a window out again and again: each widget ends its update with a pass over everything inside
// it, a Flex passes over its children twice, and each element ends with a pass over the whole window. The work doubles
// with every Flex inside another one, and each pass reads `grow` and `stretch` from Lua. What a pass does depends only
// on the widget, on what is inside it and on a few values from outside (Ps3Inputs). A pass that changed nothing
// would change nothing again, as long as those are the same. So such a widget gets a mark, and the next pass leaves it
// out. Whatever changes a widget takes the mark from it and from everything around it. A widget is marked only if all
// inside it is marked, so one look at the outermost widget is enough.
//
// Properties. Upstream makes three registry references and looks for an __index function for every property of a
// widget, most of which are absent. A table without a metatable is read directly here.
//
// Events. Upstream gives each widget twelve handlers, 48 blocks of memory. MyGUI calls a virtual function before each
// of these events, and the widgets use that instead.
//
// A script that changes `external` of a widget in place, and updates neither the widget nor what it is in, sees the
// change at the next update of one of the two; upstream shows it as soon as anything in the window is updated.
//
// USRDIR/config/lua-ui-original (any content) keeps the upstream way. USRDIR/config/lua-ui-verify does everything both
// ways, uses the upstream result and reports each difference.

#include <cstdint>
#include <string_view>

#include <MyGUI_Types.h>
#include <sol/sol.hpp>

namespace LuaUi
{
    class WidgetExtension;

    enum class Ps3UiMode : std::uint8_t
    {
        Unknown,
        Original,
        Fast,
        Verify,
    };

    // All of this is in widget.cpp, unless it says otherwise. The windows live on the main thread only.
    extern Ps3UiMode gPs3UiMode;
    extern std::uint32_t gPs3UiChanges; // one more for each change that a layout pass makes
    extern std::uint32_t gPs3UiVolatiles; // one more for each visit of a widget that every pass has to visit

    Ps3UiMode ps3ReadUiMode();
    inline Ps3UiMode ps3UiMode()
    {
        return gPs3UiMode == Ps3UiMode::Unknown ? ps3ReadUiMode() : gPs3UiMode;
    }

    // Counts a comparison of verify mode; the texts are for the log if it failed.
    void ps3UiChecked(bool same, std::string_view what, std::string_view where);

    enum class Ps3Field : std::uint8_t
    {
        Missing, // nothing was pushed
        Found, // two values were pushed: the table and the value of the field
        Unusual, // nothing was pushed; the upstream code has to look
    };

    Ps3Field ps3PushField(lua_State* lua, int registryIndex, std::string_view field);

    // What a pass reads from outside the widget.
    struct Ps3Inputs
    {
        MyGUI::IntSize parentSize;
        MyGUI::IntCoord forced;
        bool forcePosition;
        bool forceSize;
        bool parentVisible;
        bool visible; // the widget's own two flags of MyGUI, which others can change
        bool inheritedVisible;

        bool operator==(const Ps3Inputs& other) const
        {
            return parentSize == other.parentSize && forced == other.forced && forcePosition == other.forcePosition
                && forceSize == other.forceSize && parentVisible == other.parentVisible && visible == other.visible
                && inheritedVisible == other.inheritedVisible;
        }
    };

    // Around the body of each updateCoord().
    class Ps3Pass
    {
    public:
        explicit Ps3Pass(WidgetExtension& widget);
        ~Ps3Pass();
        Ps3Pass(const Ps3Pass&) = delete;
        Ps3Pass& operator=(const Ps3Pass&) = delete;

        // The pass would change nothing.
        bool skip() const { return mSkip; }
        // The pass came to its end; without this call it threw.
        void finish();

    private:
        WidgetExtension& mWidget;
        std::uint32_t mChanges;
        std::uint32_t mVolatiles;
        bool mSkip;
        bool mRunning;
        bool mCheck; // verify mode does it nevertheless

        void leave(bool changed);
    };

    // textedit.cpp: upstream sizes the edit box of a LuaTextEdit at every pass, which also brings its text into view.
    // Done here for the ones inside a widget that is left out.
    void ps3RefreshTextEdits(const WidgetExtension& inside);

    // For the class body of a widget: what registerEvents() does upstream.
#define PS3_LUAUI_EVENTS                                                                                               \
protected:                                                                                                             \
    void onKeyButtonPressed(MyGUI::KeyCode key, MyGUI::Char ch) override                                               \
    {                                                                                                                  \
        Base::onKeyButtonPressed(key, ch);                                                                             \
        ps3KeyPress(key, ch);                                                                                          \
    }                                                                                                                  \
    void onKeyButtonReleased(MyGUI::KeyCode key) override                                                              \
    {                                                                                                                  \
        Base::onKeyButtonReleased(key);                                                                                \
        ps3KeyRelease(key);                                                                                            \
    }                                                                                                                  \
    void onMouseButtonClick() override                                                                                 \
    {                                                                                                                  \
        Base::onMouseButtonClick();                                                                                    \
        ps3MouseClick();                                                                                               \
    }                                                                                                                  \
    void onMouseButtonDoubleClick() override                                                                           \
    {                                                                                                                  \
        Base::onMouseButtonDoubleClick();                                                                              \
        ps3MouseDoubleClick();                                                                                         \
    }                                                                                                                  \
    void onMouseButtonPressed(int left, int top, MyGUI::MouseButton button) override                                   \
    {                                                                                                                  \
        Base::onMouseButtonPressed(left, top, button);                                                                 \
        ps3MousePress(left, top, button);                                                                              \
    }                                                                                                                  \
    void onMouseButtonReleased(int left, int top, MyGUI::MouseButton button) override                                  \
    {                                                                                                                  \
        Base::onMouseButtonReleased(left, top, button);                                                                \
        ps3MouseRelease(left, top, button);                                                                            \
    }                                                                                                                  \
    void onMouseMove(int left, int top) override                                                                       \
    {                                                                                                                  \
        Base::onMouseMove(left, top);                                                                                  \
        ps3MouseMove(left, top);                                                                                       \
    }                                                                                                                  \
    void onMouseDrag(int left, int top, MyGUI::MouseButton button) override                                            \
    {                                                                                                                  \
        Base::onMouseDrag(left, top, button);                                                                          \
        ps3MouseDrag(left, top, button);                                                                               \
    }                                                                                                                  \
    void onMouseSetFocus(MyGUI::Widget* old) override                                                                  \
    {                                                                                                                  \
        Base::onMouseSetFocus(old);                                                                                    \
        ps3FocusGain();                                                                                                \
    }                                                                                                                  \
    void onMouseLostFocus(MyGUI::Widget* now) override                                                                 \
    {                                                                                                                  \
        Base::onMouseLostFocus(now);                                                                                   \
        ps3FocusLoss();                                                                                                \
    }                                                                                                                  \
    void onKeySetFocus(MyGUI::Widget* old) override                                                                    \
    {                                                                                                                  \
        Base::onKeySetFocus(old);                                                                                      \
        ps3FocusGain();                                                                                                \
    }                                                                                                                  \
    void onKeyLostFocus(MyGUI::Widget* now) override                                                                   \
    {                                                                                                                  \
        Base::onKeyLostFocus(now);                                                                                     \
        ps3FocusLoss();                                                                                                \
    }
}

#endif
