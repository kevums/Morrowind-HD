#ifndef OPENMW_LUAUI_WIDGET
#define OPENMW_LUAUI_WIDGET

#include <functional>
#include <map>
#include <vector>

#include <MyGUI_Widget.h>
#include <sol/sol.hpp>

#include <components/lua/asyncpackage.hpp>

#include "properties.hpp"
#include "ps3ui.hpp"

namespace LuaUi
{
    /*
     * extends MyGUI::Widget and its child classes
     * memory ownership is controlled by MyGUI
     * it is important not to call any WidgetExtension methods after destroying the MyGUI::Widget
     */
    class WidgetExtension
    {
    public:
        using Warnings = std::vector<std::string>;
        WidgetExtension();

        virtual ~WidgetExtension() = default;

        // must be called after creating the underlying MyGUI::Widget
        void initialize(lua_State* lua, MyGUI::Widget* self, bool isRoot);
        // must be called after before destroying the underlying MyGUI::Widget
        virtual void deinitialize();

        MyGUI::Widget* widget() const { return mWidget; }

        bool isRoot() const { return mElementRoot; }
        WidgetExtension* getParent() const { return mParent; }
        void detachFromParent();

        void detachChildrenIf(auto&& predicate) { detachChildrenIf(predicate, mChildren); }
        void detachTemplateChildrenIf(auto&& predicate) { detachChildrenIf(predicate, mTemplateChildren); }

        void reset();

        const std::vector<WidgetExtension*>& children() { return mChildren; }
        void setChildren(const std::vector<WidgetExtension*>&);

        const std::vector<WidgetExtension*>& templateChildren() { return mTemplateChildren; }
        void setTemplateChildren(const std::vector<WidgetExtension*>&);

        void setCallback(const std::string&, const LuaUtil::Callback&);
        void clearCallbacks();

        void setProperties(const sol::main_object& props);
        void setTemplateProperties(const sol::main_object& props)
        {
            ps3Touch();
            mTemplateProperties = props;
        }

        void setExternal(const sol::main_object& external)
        {
            ps3Touch();
            mExternal = external;
        }

        MyGUI::IntCoord forcedCoord();
        void forceCoord(const MyGUI::IntCoord& offset);
        void forceSize(const MyGUI::IntSize& size);
        void forcePosition(const MyGUI::IntPoint& pos);
        void clearForced();

        virtual void updateCoord();

        const sol::main_table& getLayout() { return mLayout; }
        void setLayout(const sol::table& layout) { mLayout = layout; }

        template <typename T>
        T externalValue(std::string_view name, const T& defaultValue) const
        {
            return parseExternal(mExternal, name, defaultValue);
        }

        virtual MyGUI::IntSize calculateSize() const;
        virtual MyGUI::IntPoint calculatePosition(const MyGUI::IntSize& size) const;
        MyGUI::IntCoord calculateCoord() const;

        virtual bool isTextInput() { return false; }
        bool collectWarnings(Warnings& warnings, int depth, bool generateWarningStrings) const;
        std::string diagnosticName() const;

        // Claude v5.36 (ps3ui.hpp). Nothing here is virtual, and the two new members lie where the compiler left gaps:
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

    protected:
        virtual void initialize();
        void registerEvents(MyGUI::Widget* w);
        void clearEvents(MyGUI::Widget* w);

        sol::object keyEvent(LuaUtil::LuaView& view, MyGUI::KeyCode) const;
        sol::object mouseEvent(LuaUtil::LuaView& view, int left, int top, MyGUI::MouseButton button) const;

        MyGUI::IntSize parentSize() const;
        virtual MyGUI::IntSize childScalingSize() const;
        virtual MyGUI::IntSize templateScalingSize() const;

        template <typename T>
        T propertyValue(std::string_view name, const T& defaultValue)
        {
            return parseProperty(mProperties, mTemplateProperties, name, defaultValue);
        }

        WidgetExtension* findDeepInTemplates(std::string_view flagName);
        std::vector<WidgetExtension*> findAllInTemplates(std::string_view flagName);

        virtual void updateTemplate();
        virtual void updateProperties();
        virtual void updateChildren() {}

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

        template <class Lambda>
        void protectedCall(Lambda&& f) const
        {
            LuaUtil::protectedCall(mLua, std::forward<Lambda>(f));
        }

        void triggerEvent(std::string_view name, sol::object argument) const;
        template <class ArgFactory>
        void propagateEvent(std::string_view name, const ArgFactory& argumentFactory) const
        {
            const WidgetExtension* w = this;
            while (w)
            {
                bool shouldPropagate = true;
                auto it = w->mCallbacks.find(name);
                if (it != w->mCallbacks.end())
                {
                    try
                    {
                        sol::object res = it->second.call(argumentFactory(w), w->mLayout);
                        shouldPropagate = res.is<bool>() && res.as<bool>();
                    }
                    catch (const std::exception& e)
                    {
                        Log(Debug::Warning) << name << " event propagation has failed: " << e.what();
                        shouldPropagate = false;
                    }
                }
                if (w->mParent && w->mPropagateEvents && shouldPropagate)
                    w = w->mParent;
                else
                    w = nullptr;
            }
        }

        bool collectUnusedWarnings(std::vector<std::string>& warnings, bool generateWarningStrings) const;

        virtual const std::vector<std::string_view>& allUsedProperties() const;

        bool mForcePosition;
        bool mForceSize;
        std::uint16_t mPs3Memo; // Ps3Inputs of the last pass, 0: none
        // offsets the position and size, used only in C++ widget code
        MyGUI::IntCoord mForcedCoord;
        // position and size in pixels
        MyGUI::IntCoord mAbsoluteCoord;
        // position and size as a ratio of parent size
        MyGUI::FloatCoord mRelativeCoord;
        // negative position offset as a ratio of this widget's size
        // used in combination with relative coord to align the widget, e. g. center it
        MyGUI::FloatSize mAnchor;

        bool mPropagateEvents;
        bool mVisible; // used to implement updateVisible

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

        // use lua_State* instead of sol::state_view because MyGUI requires a default constructor
        lua_State* mLua;
        MyGUI::Widget* mWidget;
        std::vector<WidgetExtension*> mChildren;
        std::vector<WidgetExtension*> mTemplateChildren;
        WidgetExtension* mSlot;
        std::map<std::string, LuaUtil::Callback, std::less<>> mCallbacks;
        sol::main_table mLayout;
        sol::main_object mProperties;
        sol::main_object mTemplateProperties;
        sol::main_object mExternal;
        WidgetExtension* mParent;
        bool mTemplateChild;
        bool mElementRoot;

        void attach(WidgetExtension* ext);
        void attachTemplate(WidgetExtension* ext);

        WidgetExtension* findDeep(std::string_view name);
        void findAll(std::string_view flagName, std::vector<WidgetExtension*>& result);

        void updateChildrenCoord();

        void keyPress(MyGUI::Widget*, MyGUI::KeyCode, MyGUI::Char);
        void keyRelease(MyGUI::Widget*, MyGUI::KeyCode);
        void mouseMove(MyGUI::Widget*, int, int);
        void mouseDrag(MyGUI::Widget*, int, int, MyGUI::MouseButton);
        void mouseClick(MyGUI::Widget*);
        void mouseDoubleClick(MyGUI::Widget*);
        void mousePress(MyGUI::Widget*, int, int, MyGUI::MouseButton);
        void mouseRelease(MyGUI::Widget*, int, int, MyGUI::MouseButton);
        void focusGain(MyGUI::Widget*, MyGUI::Widget*);
        void focusLoss(MyGUI::Widget*, MyGUI::Widget*);

        void updateVisible();

        void detachChildrenIf(auto&& predicate, std::vector<WidgetExtension*>& children)
        {
            for (auto it = children.begin(); it != children.end();)
            {
                if (predicate(*it))
                {
                    ps3Touch();
                    (*it)->detachFromParent();
                    it = children.erase(it);
                }
                else
                    ++it;
            }
        }
    };

    class LuaWidget : public MyGUI::Widget, public WidgetExtension
    {
        MYGUI_RTTI_DERIVED(LuaWidget)
        PS3_LUAUI_EVENTS
    };
}

#endif // !OPENMW_LUAUI_WIDGET
