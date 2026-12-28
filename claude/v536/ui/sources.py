"""The files of components/lua_ui with the changes of v5.36, made from the upstream text (each place must exist once).

  python -B claude/v536/ui/sources.py          writes them to claude/v536/ui/out/ to be read
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPSTREAM = HERE.parents[2] / 'openmw-ps3/upstream/openmw/components/lua_ui'


class Text:
    def __init__(self, name):
        self.name = name
        self.text = (UPSTREAM / name).read_bytes().replace(b'\r\n', b'\n').decode()

    def once(self, old, new):
        assert self.text.count(old) == 1, (self.name, self.text.count(old), old[:100])
        self.text = self.text.replace(old, new)
        return self

    def after(self, old, new):
        return self.once(old, old + new)

    def before(self, old, new):
        return self.once(old, new + old)


def properties():
    t = Text('properties.hpp')
    t.after('#include <components/misc/color.hpp>\n', '\n#include "ps3ui.hpp"\n')
    a = t.text.index('    template <typename T, typename LuaT>\n    sol::optional<T> parseValue(')
    b = t.text.index('#endif // !OPENMW_LUAUI_PROPERTIES')
    t.text = t.text[:a] + '''    template <typename T, typename LuaT>
    T ps3Convert(const LuaT& luaT)
    {
        if constexpr (isMyGuiIntVector<T>())
            return T(static_cast<int>(luaT.x()), static_cast<int>(luaT.y()));
        else if constexpr (isMyGuiVector<T>())
            return T(luaT.x(), luaT.y());
        else if constexpr (isMyGuiColor<T>())
            return T(luaT.r(), luaT.g(), luaT.b(), luaT.a());
        else
            return luaT;
    }

    // As upstream.
    template <typename T, typename LuaT, class Reference>
    sol::optional<T> ps3UpstreamValue(const Reference& reference, std::string_view field, std::string_view errorPrefix)
    {
        const sol::object table(reference);
        sol::object opt = LuaUtil::getFieldOrNil(table, field);
        if (opt != sol::nil && !opt.is<LuaT>())
        {
            std::string error(errorPrefix);
            error += " \\"";
            error += field;
            error += "\\" has an invalid value \\"";
            error += LuaUtil::toString(opt);
            error += "\\"";
            throw std::logic_error(error);
        }
        if (!opt.is<LuaT>())
            return sol::nullopt;

        return ps3Convert<T, LuaT>(opt.as<LuaT>());
    }

    // The same without registry references (ps3ui.hpp). Whatever is unusual, a value of a wrong type included, goes to
    // the upstream code. The additional parameters of the functions below only give them other names than those which
    // objects compiled with the upstream header carry along; the linker keeps one body for each name.
    template <typename T, typename LuaT, class Reference>
    sol::optional<T> ps3Value(const Reference& table, std::string_view field, std::string_view errorPrefix)
    {
        if (ps3UiMode() == Ps3UiMode::Original)
            return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);

        sol::optional<T> value;
        lua_State* const lua = table.lua_state();
        const Ps3Field found = ps3PushField(lua, table.registry_index(), field);
        if (found == Ps3Field::Unusual)
            return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
        if (found == Ps3Field::Found)
        {
            const bool valid = sol::stack::check<LuaT>(lua, -1, &sol::no_panic);
            if (valid)
                value = ps3Convert<T, LuaT>(sol::stack::get<LuaT>(lua, -1));
            lua_pop(lua, 2);
            if (!valid)
                return ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
        }
        if (ps3UiMode() == Ps3UiMode::Verify)
        {
            const sol::optional<T> upstream = ps3UpstreamValue<T, LuaT>(table, field, errorPrefix);
            ps3UiChecked(upstream.has_value() == value.has_value() && (!value.has_value() || *upstream == *value),
                "property", field);
            return upstream;
        }
        return value;
    }

    template <typename T, int Version = 536, class Reference>
    sol::optional<T> parseValue(const Reference& table, std::string_view field, std::string_view errorPrefix)
    {
        if constexpr (isMyGuiVector<T>())
            return ps3Value<T, osg::Vec2f>(table, field, errorPrefix);
        else if constexpr (isMyGuiColor<T>())
            return ps3Value<T, Misc::Color>(table, field, errorPrefix);
        else
            return ps3Value<T, T>(table, field, errorPrefix);
    }

    template <typename T, int Version = 536, class Reference>
    T parseProperty(
        const Reference& props, const Reference& templateProps, std::string_view field, const T& defaultValue)
    {
        auto propOptional = parseValue<T>(props, field, "Property");
        auto templateOptional = parseValue<T>(templateProps, field, "Template property");

        if (propOptional.has_value())
            return propOptional.value();
        else if (templateOptional.has_value())
            return templateOptional.value();
        else
            return defaultValue;
    }

    template <typename T, int Version = 536, class Reference>
    T parseExternal(const Reference& external, std::string_view field, const T& defaultValue)
    {
        auto optional = parseValue<T>(external, field, "External value");

        return optional.value_or(defaultValue);
    }
}

''' + t.text[b:]
    return t.text


def widget_hpp():
    t = Text('widget.hpp')
    t.after('#include "properties.hpp"\n', '#include "ps3ui.hpp"\n')
    t.once('''        void setTemplateProperties(const sol::main_object& props) { mTemplateProperties = props; }

        void setExternal(const sol::main_object& external) { mExternal = external; }
''', '''        void setTemplateProperties(const sol::main_object& props)
        {
            ps3Touch();
            mTemplateProperties = props;
        }

        void setExternal(const sol::main_object& external)
        {
            ps3Touch();
            mExternal = external;
        }
''')
    t.before('''    protected:
        virtual void initialize();
''', '''        // Claude v5.36 (ps3ui.hpp). Nothing here is virtual, and the two new members lie where the compiler left gaps:
        // objects compiled with the upstream header stay valid.

        // Something about this widget changes: takes the mark from it and from everything around it.
        void ps3Touch()
        {
            for (WidgetExtension* w = this; w; w = w->mParent)
                w->mPs3Flags &= static_cast<std::uint8_t>(~Ps3Stable);
        }

        // For a Flex, which places its children anew at every pass. Both tell whether that is a change.
        bool ps3ClearForced()
        {
            const bool changed = !mForcePosition || !mForceSize;
            mForcePosition = false;
            mForceSize = false;
            return changed;
        }
        bool ps3Force(const MyGUI::IntPoint& position, const MyGUI::IntSize& size)
        {
            const MyGUI::IntCoord coord(position, size);
            const bool changed = mForcedCoord != coord;
            mForcePosition = true;
            mForceSize = true;
            mForcedCoord = coord;
            return changed;
        }

        // Upstream's handlers for these two were cleared.
        void ps3DropPressAndDrag() { mPs3Flags |= Ps3NoPress; }

        bool ps3IsInside(const WidgetExtension& other) const
        {
            const WidgetExtension* w = this;
            while (w && w != &other)
                w = w->mParent;
            return w != nullptr;
        }

        // A key in the layout or in the properties that nothing uses, here or in the content.
        bool ps3HasUnusedKeys() const;

''')
    t.after('''        virtual void updateChildren() {}
''', '''
        // What upstream's updateCoord() does; that one is for the outside and leaves out needless passes.
        void ps3UpdateOwnCoord();

        // From the virtual functions of MyGUI, see PS3_LUAUI_EVENTS.
        void ps3KeyPress(MyGUI::KeyCode code, MyGUI::Char ch)
        {
            if (mPs3Flags & Ps3Direct)
                keyPress(mWidget, code, ch);
        }
        void ps3KeyRelease(MyGUI::KeyCode code)
        {
            if (mPs3Flags & Ps3Direct)
                keyRelease(mWidget, code);
        }
        void ps3MouseClick()
        {
            if (mPs3Flags & Ps3Direct)
                mouseClick(mWidget);
        }
        void ps3MouseDoubleClick()
        {
            if (mPs3Flags & Ps3Direct)
                mouseDoubleClick(mWidget);
        }
        void ps3MousePress(int left, int top, MyGUI::MouseButton button)
        {
            if ((mPs3Flags & (Ps3Direct | Ps3NoPress)) == Ps3Direct)
                mousePress(mWidget, left, top, button);
        }
        void ps3MouseRelease(int left, int top, MyGUI::MouseButton button)
        {
            if (mPs3Flags & Ps3Direct)
                mouseRelease(mWidget, left, top, button);
        }
        void ps3MouseMove(int left, int top)
        {
            if (mPs3Flags & Ps3Direct)
                mouseMove(mWidget, left, top);
        }
        void ps3MouseDrag(int left, int top, MyGUI::MouseButton button)
        {
            if ((mPs3Flags & (Ps3Direct | Ps3NoPress)) == Ps3Direct)
                mouseDrag(mWidget, left, top, button);
        }
        void ps3FocusGain()
        {
            if (mPs3Flags & Ps3Direct)
                focusGain(mWidget, nullptr);
        }
        void ps3FocusLoss()
        {
            if (mPs3Flags & Ps3Direct)
                focusLoss(mWidget, nullptr);
        }
''')
    t.after('''        bool mForcePosition;
        bool mForceSize;
''', '''        std::uint16_t mPs3Memo; // Ps3Inputs of the last pass, 0: none
''')
    t.once('''        bool mVisible; // used to implement updateVisible

    private:
''', '''        bool mVisible; // used to implement updateVisible

    private:
        friend class Ps3Pass;
        enum Ps3Flags : std::uint8_t
        {
            Ps3Stable = 1, // the last pass changed nothing, and nothing has changed since
            Ps3Direct = 2, // events come from the virtual functions
            Ps3NoPress = 4, // but not these: see ps3DropPressAndDrag()
            Ps3Updating = 8, // the properties are only half there: no mark
        };
        std::uint8_t mPs3Flags;

        Ps3Inputs ps3Inputs() const;

''')
    t.once('''                if (predicate(*it))
                {
                    (*it)->detachFromParent();
''', '''                if (predicate(*it))
                {
                    ps3Touch();
                    (*it)->detachFromParent();
''')
    t.once('''        MYGUI_RTTI_DERIVED(LuaWidget)
''', '''        MYGUI_RTTI_DERIVED(LuaWidget)
        PS3_LUAUI_EVENTS
''')
    return t.text


def widget_cpp():
    t = Text('widget.cpp')
    t.once('''#include <SDL_events.h>
#include <components/sdlutil/sdlmappings.hpp>
#include <ranges>
''', '''#include <MyGUI_TextBox.h>
#include <SDL_events.h>
#include <components/debug/debuglog.hpp>
#include <components/sdlutil/sdlmappings.hpp>

#include <array>
#include <cstdio>
#include <new>
#include <ranges>
''')
    t.once('''namespace LuaUi
{
    WidgetExtension::WidgetExtension()
''', '''namespace LuaUi
{
#include "ps3ui.inc"

    WidgetExtension::WidgetExtension()
''')
    t.once('''        , mForceSize(false)
        , mPropagateEvents(true)
        , mVisible(true)
''', '''        , mForceSize(false)
        , mPs3Memo(0)
        , mPropagateEvents(true)
        , mVisible(true)
        , mPs3Flags(0)
''')
    t.once('''        // \\todo might be more efficient to only register these if there are Lua callbacks
        registerEvents(mWidget);
''', '''        // \\todo might be more efficient to only register these if there are Lua callbacks
        if (ps3UiMode() == Ps3UiMode::Original)
            registerEvents(mWidget);
        else
            mPs3Flags |= Ps3Direct;
''')
    t.once('''        clearCallbacks();
        clearEvents(mWidget);

''', '''        clearCallbacks();
        clearEvents(mWidget);
        mPs3Flags = 0;
        ps3ReleaseMemo(mPs3Memo);
        mPs3Memo = 0;

''')
    t.once('''        // detach all children from the slot widget, in case it gets destroyed
''', '''        ps3Touch();
        // detach all children from the slot widget, in case it gets destroyed
''')
    t.once('''        bool inheritedVisible = mVisible && (parent == nullptr || parent->getInheritedVisible());
        widget()->setVisible(inheritedVisible);
''', '''        bool inheritedVisible = mVisible && (parent == nullptr || parent->getInheritedVisible());
        if (widget()->getVisible() != inheritedVisible)
            ++gPs3UiChanges;
        widget()->setVisible(inheritedVisible);
        // MyGUI keeps a second flag, which can be wrong after a move to another parent and then stays so. That may be put
        // right by others at any time, so there is no mark until it is.
        if (widget()->getInheritedVisible() != inheritedVisible)
            ++gPs3UiChanges;
''')
    t.once('''    void WidgetExtension::detachFromParent()
    {
        mParent = nullptr;
''', '''    void WidgetExtension::detachFromParent()
    {
        ps3Touch();
        mParent = nullptr;
''')
    t.once('''    void WidgetExtension::setChildren(const std::vector<WidgetExtension*>& children)
    {
''', '''    void WidgetExtension::setChildren(const std::vector<WidgetExtension*>& children)
    {
        ps3Touch();
''')
    t.once('''    void WidgetExtension::setTemplateChildren(const std::vector<WidgetExtension*>& children)
    {
''', '''    void WidgetExtension::setTemplateChildren(const std::vector<WidgetExtension*>& children)
    {
        ps3Touch();
''')
    for name in ('forceCoord(const MyGUI::IntCoord& offset)', 'forcePosition(const MyGUI::IntPoint& pos)',
                 'forceSize(const MyGUI::IntSize& size)', 'clearForced()'):
        t.once('    void WidgetExtension::' + name + '\n    {\n', '    void WidgetExtension::' + name + '\n    {\n        ps3Touch();\n')
    t.once('''    void WidgetExtension::updateCoord()
    {
        updateVisible();

        MyGUI::IntCoord oldCoord = mWidget->getCoord();
        MyGUI::IntCoord newCoord = calculateCoord();

        if (oldCoord != newCoord)
            mWidget->setCoord(newCoord);
        updateChildrenCoord();
    }
''', '''    void WidgetExtension::updateCoord()
    {
        Ps3Pass pass(*this);
        if (pass.skip())
            return;
        ps3UpdateOwnCoord();
        pass.finish();
    }

    void WidgetExtension::ps3UpdateOwnCoord()
    {
        updateVisible();

        MyGUI::IntCoord oldCoord = mWidget->getCoord();
        MyGUI::IntCoord newCoord = calculateCoord();

        if (oldCoord != newCoord)
        {
            ++gPs3UiChanges;
            mWidget->setCoord(newCoord);
        }
        updateChildrenCoord();
    }
''')
    t.once('''        mProperties = props;
        updateProperties();
''', '''        ps3Touch();
        mPs3Flags |= Ps3Updating; // stays if this throws, until it works
        mProperties = props;
        updateProperties();
        mPs3Flags &= static_cast<std::uint8_t>(~Ps3Updating);
''')
    return t.text


def flex_cpp():
    t = Text('flex.cpp')
    t.once('''            w->clearForced();
''', '''            if (w->ps3ClearForced())
                ++gPs3UiChanges;
''')
    t.once('''        mChildrenSize = childrenSize;
''', '''        if (mChildrenSize != childrenSize)
            ++gPs3UiChanges;
        mChildrenSize = childrenSize;
''')
    t.once('''            w->forcePosition(childPosition);
            w->forceSize(size);
''', '''            if (w->ps3Force(childPosition, size))
                ++gPs3UiChanges;
''')
    t.once('''        updateChildren();
        WidgetExtension::updateCoord();
''', '''        Ps3Pass pass(*this);
        if (pass.skip())
            return;
        updateChildren();
        ps3UpdateOwnCoord();
        pass.finish();
''')
    return t.text


def flex_hpp():
    return Text('flex.hpp').once('        MYGUI_RTTI_DERIVED(LuaFlex)\n',
                                 '        MYGUI_RTTI_DERIVED(LuaFlex)\n        PS3_LUAUI_EVENTS\n').text


def container_cpp():
    t = Text('container.cpp')
    t.once('''        mInnerSize = innerSize;
        mOuterSize = outerSize;
''', '''        if (mInnerSize != innerSize || mOuterSize != outerSize)
            ++gPs3UiChanges;
        mInnerSize = innerSize;
        mOuterSize = outerSize;
''')
    t.once('''        updateSizeToFit();
        WidgetExtension::updateCoord();
''', '''        Ps3Pass pass(*this);
        if (pass.skip())
            return;
        updateSizeToFit();
        ps3UpdateOwnCoord();
        pass.finish();
''')
    return t.text


def container_hpp():
    # at the end: the class overrides functions of its second base, which adds entries to the table of the first
    return Text('container.hpp').once('''        MyGUI::IntSize mInnerSize;
        MyGUI::IntSize mOuterSize;
''', '''        MyGUI::IntSize mInnerSize;
        MyGUI::IntSize mOuterSize;

        PS3_LUAUI_EVENTS
''').text


def text_hpp():
    return Text('text.hpp').once('        MYGUI_RTTI_DERIVED(LuaText)\n',
                                 '        MYGUI_RTTI_DERIVED(LuaText)\n        PS3_LUAUI_EVENTS\n').text


def text_cpp():
    return Text('text.cpp').once('''        MyGUI::TextBox::setCaption(caption);
''', '''        ps3Touch();
        MyGUI::TextBox::setCaption(caption);
''').text


def textedit_hpp():
    t = Text('textedit.hpp')
    t.once('        MYGUI_RTTI_DERIVED(LuaTextEdit)\n', '        MYGUI_RTTI_DERIVED(LuaTextEdit)\n        PS3_LUAUI_EVENTS\n')
    t.once('''    private:
        void textChange(MyGUI::EditBox*);
''', '''    private:
        friend void ps3RefreshTextEdits(const WidgetExtension& inside);
        void textChange(MyGUI::EditBox*);
''')
    t.once('''    public:
        bool isTextInput() override { return mEditBox->getEditStatic(); }
''', '''    public:
        ~LuaTextEdit() override;
        bool isTextInput() override { return mEditBox->getEditStatic(); }
''')
    return t.text


def textedit_cpp():
    t = Text('textedit.cpp')
    t.once('''namespace LuaUi
{
    void LuaTextEdit::initialize()
    {
''', '''namespace LuaUi
{
    namespace
    {
        std::vector<LuaTextEdit*> sPs3TextEdits; // the live ones
    }

    void ps3RefreshTextEdits(const WidgetExtension& inside)
    {
        for (LuaTextEdit* edit : sPs3TextEdits)
            if (edit->ps3IsInside(inside))
                edit->mEditBox->setSize(edit->widget()->getSize());
    }

    LuaTextEdit::~LuaTextEdit()
    {
        std::erase(sPs3TextEdits, this);
    }

    void LuaTextEdit::initialize()
    {
        sPs3TextEdits.push_back(this);
''')
    t.once('''        clearEvents(mEditBox);
''', '''        clearEvents(mEditBox);
        std::erase(sPs3TextEdits, this);
''')
    t.once('''        WidgetExtension::updateCoord();
        mEditBox->setSize(widget()->getSize());
''', '''        Ps3Pass pass(*this);
        if (pass.skip())
            return;
        ps3UpdateOwnCoord();
        mEditBox->setSize(widget()->getSize());
        if (mAutoSize)
            ++gPs3UiChanges; // the size follows what is typed: never marked
        else
            ++gPs3UiVolatiles;
        pass.finish();
''')
    return t.text


def image_hpp():
    return Text('image.hpp').once('        MYGUI_RTTI_DERIVED(LuaImage)\n',
                                  '        MYGUI_RTTI_DERIVED(LuaImage)\n        PS3_LUAUI_EVENTS\n').text


def window_hpp():
    return Text('window.hpp').once('        MYGUI_RTTI_DERIVED(LuaWindow)\n',
                                   '        MYGUI_RTTI_DERIVED(LuaWindow)\n        PS3_LUAUI_EVENTS\n').text


def window_cpp():
    return Text('window.cpp').once('''        for (auto& [w, _] : mActionWidgets)
        {
            w->eventMouseButtonPressed.clear();
            w->eventMouseDrag.clear();
        }
''', '''        for (auto& [w, ext] : mActionWidgets)
        {
            w->eventMouseButtonPressed.clear();
            w->eventMouseDrag.clear();
            ext->ps3DropPressAndDrag();
        }
''').text


def element_cpp():
    t = Text('element.cpp')
    t.once('''            WidgetExtension::Warnings dummy;
            if (mRoot->collectWarnings(dummy, 0, false))
''', '''            WidgetExtension::Warnings dummy;
            bool unused;
            if (ps3UiMode() == Ps3UiMode::Original)
                unused = mRoot->collectWarnings(dummy, 0, false);
            else
            {
                unused = mRoot->ps3HasUnusedKeys();
                if (ps3UiMode() == Ps3UiMode::Verify)
                    ps3UiChecked(unused == mRoot->collectWarnings(dummy, 0, false), "warning", mRoot->diagnosticName());
            }
            if (unused)
''')
    return t.text


def plain(name):
    return lambda: Text(name).text


HEADERS = {'properties.hpp': properties, 'widget.hpp': widget_hpp, 'flex.hpp': flex_hpp, 'container.hpp': container_hpp,
           'text.hpp': text_hpp, 'textedit.hpp': textedit_hpp, 'image.hpp': image_hpp, 'window.hpp': window_hpp}
SOURCES = {'widget.cpp': widget_cpp, 'element.cpp': element_cpp, 'util.cpp': plain('util.cpp'), 'text.cpp': text_cpp,
           'textedit.cpp': textedit_cpp, 'window.cpp': window_cpp, 'image.cpp': plain('image.cpp'),
           'container.cpp': container_cpp, 'flex.cpp': flex_cpp}
ADDED = ('ps3ui.hpp', 'ps3ui.inc')   # from new/, as they are


def everything():
    files = {name: make() for name, make in (HEADERS | SOURCES).items()}
    files |= {name: (HERE / 'new' / name).read_bytes().replace(b'\r\n', b'\n').decode() for name in ADDED}
    return files


if __name__ == '__main__':
    out = HERE / 'out'
    out.mkdir(exist_ok=True)
    for name, text in everything().items():
        (out / name).write_text(text, newline='\n', encoding='utf-8')
    print(len(everything()), 'files in', out)
