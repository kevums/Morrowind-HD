"""The two edits: an item list whose window a script has switched off keeps no widgets (v5.36)."""


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def header(text):
    """itemview.hpp, used by the two members built here only. The new member stands last, so all other offsets stay; the
    objects of the class are made in itemview.cpp alone (registerComponents)."""
    text = once(text, "        void resetScrollBars();\n", """        void resetScrollBars();

        /// PS3: a script has switched the window of this list off (or on again), see WindowManager::setDisabledByLua.
        /// Returns true if that is a change.
        bool ps3SetSwitchedOff(bool off);
""")
    return once(text, "        void updateControllerFocus(int prevFocus, int newFocus);\n",
                "        void updateControllerFocus(int prevFocus, int newFocus);\n\n"
                "        bool ps3Unseen() const;\n        bool mPs3SwitchedOff = false;\n")


def view(text):
    """itemview.cpp"""
    text = once(text, "#include <cmath>\n", "#include <cmath>\n#include <cstdio>\n")
    text = once(text, "    void ItemView::update()\n    {\n", """    // PS3, v5.36: a window that a script has switched off (WindowBase::mDisabledByLua) cannot be shown before the script
    // switches it on again. Its list still made one icon with four parts for every item, at every change of the pack:
    // 240 items took about a quarter of a second in the emulator in the first frame of a mod's own window, and the memory
    // stayed taken. Such a list now keeps its model and its numbers up to date and has no widgets; it is built when the
    // window is switched on again. The file config/hidden-lists-built brings the old way back.
    bool ItemView::ps3Unseen() const
    {
        static const bool sBuilt = [] {
            std::FILE* const file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/hidden-lists-built", "rb");
            if (file)
                std::fclose(file);
            return file != nullptr;
        }();
        return mPs3SwitchedOff && !sBuilt && !getInheritedVisible();
    }

    bool ItemView::ps3SetSwitchedOff(bool off)
    {
        if (mPs3SwitchedOff == off)
            return false;
        mPs3SwitchedOff = off;
        if (ps3Unseen())
            while (mScrollView->getChildCount())
                MyGUI::Gui::getInstance().destroyWidget(mScrollView->getChildAt(0));
        return true;
    }

    void ItemView::update()
    {
""")
    text = once(text, "        mModel->update();\n\n", """        mModel->update();

        if (ps3Unseen())
        {
            // The numbers layoutWidgets() would leave behind.
            const int height = mScrollView->getHeight();
            mRows = std::max(height / 42, 1);
            mItemCount = static_cast<int>(mModel->getItemCount());
            if (static_cast<int>(std::ceil(mItemCount / float(mRows))) > mScrollView->getWidth() / 42)
                mRows = std::max((height - 18) / 42, 1);
            if (Settings::gui().mControllerMenus)
                mControllerFocus = mItemCount > 0 ? std::clamp(mControllerFocus, 0, mItemCount - 1) : -1;
            return;
        }

""")
    # The focus of a list without widgets: only its number is kept.
    return once(text, "        if (!mItemCount)\n            return;\n\n        MyGUI::Widget* dragArea = mScrollView->getChildAt(0);\n",
                "        if (!mItemCount || !mScrollView->getChildCount())\n            return;\n\n"
                "        MyGUI::Widget* dragArea = mScrollView->getChildAt(0);\n")


def windows(text):
    """windowmanagerimp.cpp, from the text of 5.35"""
    text = once(text, "    void WindowManager::setDisabledByLua(std::string_view windowId, bool disabled)\n    {\n"
                "        mLuaIdToWindow.at(windowId)->setDisabledByLua(disabled);\n        updateVisible();\n    }\n",
                """    void WindowManager::setDisabledByLua(std::string_view windowId, bool disabled)
    {
        WindowBase* const window = mLuaIdToWindow.at(windowId);
        window->setDisabledByLua(disabled);
#if defined(__PSL1GHT__)
        // A list of items that nobody can see keeps no widgets (itemview.cpp); it gets them back here.
        if (ItemView* const list = ps3ItemList(window->mMainWidget))
            if (list->ps3SetSwitchedOff(disabled) && !disabled)
                list->update();
#endif
        updateVisible();
    }
""")
    text = once(text, "    void WindowManager::clear()\n    {\n", """#if defined(__PSL1GHT__)
    namespace
    {
        ItemView* ps3ItemList(MyGUI::Widget* widget)
        {
            if (ItemView* const list = widget->castType<ItemView>(false))
                return list;
            for (std::size_t i = 0; i < widget->getChildCount(); ++i)
                if (ItemView* const list = ps3ItemList(widget->getChildAt(i)))
                    return list;
            return nullptr;
        }
    }
#endif

    void WindowManager::clear()
    {
""")
    return once(text, "            window->clear();\n            window->setDisabledByLua(false);\n", """            window->clear();
            window->setDisabledByLua(false);
#if defined(__PSL1GHT__)
            if (ItemView* const list = ps3ItemList(window->mMainWidget)) // clear() has taken its model away
                list->ps3SetSwitchedOff(false);
#endif
""")
