"""windowmanagerimp.cpp for 5.37: the companion's side belongs to the mod's windows too. From the text of 5.36."""


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def windows(text):
    text = once(text, "    std::atomic<unsigned> ps3InventorySample{0}, ps3InventoryClaimed{0};\n    bool ps3InventoryTab = false;\n"
                "    void ps3InventoryPublish()\n",
                "    std::atomic<unsigned> ps3InventorySample{0}, ps3InventoryClaimed{0};\n    bool ps3InventoryTab = false;\n"
                "    // v5.37, set by WindowManager::setDisabledByLua: the companion's window is switched off (it is made on demand);\n"
                "    // the scripts have a count prompt open or an item in the hand; the Close button of their companion window.\n"
                "    bool ps3CompanionOff = false, ps3InventoryHolds = false, ps3InventoryExit = false;\n"
                "    bool ps3ScriptsPane = false; // the windows on the screen are the scripts', nothing of the game lies over them\n"
                "    void ps3InventoryPublish(bool covered)\n")
    text = once(text, "            | (ps3InventoryTab ? 8U : 0U) | (moved ? 16U : 0U), std::memory_order_relaxed);\n",
                "            | (ps3InventoryTab ? 8U : 0U) | (moved ? 16U : 0U) | (covered ? 32U : 0U), std::memory_order_relaxed);\n")

    # From v537-c on: the input manager sends the wand's Square, Triangle and Select on only then (claude/v537/input).
    text = once(text, 'extern "C" void openmwPs3InventoryClaim()\n',
                'extern "C" bool openmwPs3ScriptsPane() noexcept\n{\n    return ps3ScriptsPane;\n}\nextern "C" void openmwPs3InventoryClaim()\n')

    # One Circle for the prompt or the carried item, the next one for the window: nobody can get stuck.
    text = once(text, "    void WindowManager::exitCurrentGuiMode()\n    {\n", """    void WindowManager::exitCurrentGuiMode()
    {
#if defined(__PSL1GHT__)
        if (std::exchange(ps3InventoryHolds, false) && ps3InventoryClaimed.load(std::memory_order_relaxed))
            return; // the scripts close their prompt, or put the item back; the window stays
#endif
""")

    text = once(text, "    void WindowManager::popGuiMode(bool forceExit)\n    {\n", """    void WindowManager::popGuiMode(bool forceExit)
    {
#if defined(__PSL1GHT__)
        ps3InventoryHolds = false;
#endif
""")

    text = once(text, "        ps3InventoryPublish();\n#if defined(__PSL1GHT__)\n", """        // Bit 32: a box of the game itself lies over the scripts' windows, their buttons are not meant.
        ps3InventoryPublish(!mCurrentModals.empty() || isConsoleMode()
            || (mMessageBoxManager && mMessageBoxManager->isInteractiveMessageBox()));
#if defined(__PSL1GHT__)
        // The scripts' Close button leaves as Circle does: a companion who would lose by the trade asks first.
        if (std::exchange(ps3InventoryExit, false) && getMode() == GM_Companion && mCurrentModals.empty())
            exitCurrentGuiMode();
""")
    text = once(text, "                    || (getMode() == GM_Barter && mTradeWindow && !mTradeWindow->isVisible()));\n",
                """                    || (getMode() == GM_Barter && mTradeWindow && !mTradeWindow->isVisible())
                    || (getMode() == GM_Companion && !mGuiModeStates[GM_Companion].mWindows.empty()
                        && !mGuiModeStates[GM_Companion].mWindows.back()->isVisible()));
            ps3ScriptsPane = paneSwitch || (ps3InventoryTab && mCurrentModals.empty() && !isConsoleMode()
                && getMode() == GM_Inventory && !(mMessageBoxManager && mMessageBoxManager->isInteractiveMessageBox()));
""")

    text = once(text, "        if (sPs3Text.field)\n        {\n            // A paired Inventory Extender window uses Select to swap panes.\n",
                "        {\n            // A paired Inventory Extender window uses Select to swap panes.\n")
    text = once(text, "            ps3UpdateTextFocus(paneSwitch);\n", "            if (sPs3Text.field)\n                ps3UpdateTextFocus(paneSwitch);\n")

    # The controller manager sends keys for the pad's buttons: Space for Cross, arrows, Tab.
    text = once(text, "    bool WindowManager::injectKeyPress(MyGUI::KeyCode key, unsigned int text, bool repeat)\n    {\n",
                """    bool WindowManager::injectKeyPress(MyGUI::KeyCode key, unsigned int text, bool repeat)
    {
#if defined(__PSL1GHT__)
        // A pad button in the scripts' own windows is theirs alone (v5.37). As a key it would move the focus of the game's
        // hidden or neighbouring buttons, and Cross would press the one that has it.
        if (ps3ScriptsPane && !repeat && text == 0 && MWBase::Environment::get().getInputManager()->joystickLastUsed())
            return true;
#endif
""")

    # The window is made at the first companion: the scripts know its name before, and what they asked for is done then.
    text = once(text, "    std::vector<MWGui::WindowBase*> WindowManager::getGuiModeWindows(GuiMode mode)\n    {\n", """#if defined(__PSL1GHT__)
    namespace
    {
        ItemView* ps3ItemList(MyGUI::Widget* widget);

        constexpr std::string_view sPs3Companion = "Companion";

        // The file config/companion-window-original: the scripts never hear of the window, as before 5.37.
        bool ps3CompanionForScripts()
        {
            static const bool sHidden = [] {
                std::FILE* const file
                    = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/companion-window-original", "rb");
                if (file)
                    std::fclose(file);
                return file != nullptr;
            }();
            return !sHidden;
        }
    }
#endif

    std::vector<MWGui::WindowBase*> WindowManager::getGuiModeWindows(GuiMode mode)
    {
""")
    text = once(text, "            mWindows.push_back(std::move(window));\n            group.swap(pending);\n",
                """            WindowBase* const made = window.get();
            if (mode == GM_Companion && ps3CompanionForScripts())
                mLuaIdToWindow.emplace(sPs3Companion, made);
            mWindows.push_back(std::move(window));
            group.swap(pending);
            if (mode == GM_Companion && ps3CompanionOff)
            {
                made->setDisabledByLua(true);
                if (ItemView* const list = ps3ItemList(made->mMainWidget))
                    list->ps3SetSwitchedOff(true);
            }
""")

    text = once(text, "        ps3InventoryTab = false;\n        mPlayerBounty = -1;\n",
                "        ps3InventoryTab = false;\n        ps3CompanionOff = ps3InventoryHolds = ps3InventoryExit = ps3ScriptsPane = false;\n        mPlayerBounty = -1;\n")

    text = once(text, "    void WindowManager::setDisabledByLua(std::string_view windowId, bool disabled)\n    {\n",
                """    void WindowManager::setDisabledByLua(std::string_view windowId, bool disabled)
    {
#if defined(__PSL1GHT__)
        // Two names no window has: what the scripts ask of the engine (ps3.lua of the inventory mod).
        if (windowId == "Ps3Holds")
        {
            ps3InventoryHolds = disabled;
            return;
        }
        if (windowId == "Ps3Exit")
        {
            ps3InventoryExit = disabled;
            return;
        }
        if (windowId == sPs3Companion && ps3CompanionForScripts())
        {
            ps3CompanionOff = disabled;
            if (!mLuaIdToWindow.contains(windowId))
                return;
        }
#endif
""")
    text = once(text, "        auto it = mLuaIdToWindow.find(windowId);\n        if (it == mLuaIdToWindow.end())\n",
                """        auto it = mLuaIdToWindow.find(windowId);
#if defined(__PSL1GHT__)
        if (it == mLuaIdToWindow.end() && windowId == sPs3Companion && ps3CompanionForScripts())
            return false;
#endif
        if (it == mLuaIdToWindow.end())
""")
    return once(text, "        for (const auto& [id, _] : mLuaIdToWindow)\n            res.push_back(id);\n",
                """        for (const auto& [id, _] : mLuaIdToWindow)
            res.push_back(id);
#if defined(__PSL1GHT__)
        if (!mLuaIdToWindow.contains(sPs3Companion) && ps3CompanionForScripts())
            res.push_back(sPs3Companion);
#endif
""")
