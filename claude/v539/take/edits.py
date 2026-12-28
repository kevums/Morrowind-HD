"""Cross takes the scroll or the book that is open (5.39, the owner's wish of 2026-12-22: "make sure that cross picks up an item when it says so").

The bar at the bottom of a scroll or a book that can be taken says "Take" beside Cross. That was so for a pad without a pointer. While a
pointer is on the screen (always with a Move wand, and with a DualShock 3 after its stick was pushed) Cross was a click where the pointer
stands, and "Take" is a small picture in the corner. Now Cross takes the thing wherever the pointer is. On one of the window's own
buttons (Close, Take, the page arrows of a book, the bar of a long scroll) Cross goes on clicking, and T and the Move button always click.
Two texts change:

controller  controllermanager.cpp (member 42): crossTakes() and Cross of a pad (DualShock 3, Navigation)
manager     inputmanagerimp.cpp (member 44): Cross of the wand

Switch file: config/reading-cross-original.
"""
NOTE = 'Cross takes the open scroll or book, as the bar at the bottom says'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def controller(text):
    line = """    // Claude (5.37): a question that waits for its answer in a loop of its own, while a save is loading for example. The controller
"""
    text = once(text, line, """    // Claude (5.39): "Take" stands beside Cross at the bottom of a scroll or a book, but with a pointer on the screen Cross only clicked
    // where that stood. Now it takes the thing from anywhere, except on a button of the window, which it goes on pressing. True: done.
    // The file config/reading-cross-original brings the click back.
    bool crossTakes()
    {
        static const bool off = [] {
            std::FILE* file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/reading-cross-original", "rb");
            if (file) std::fclose(file);
            return file != nullptr;
        }();
        const auto windows = MWBase::Environment::get().getWindowManager();
        auto& gui = MyGUI::InputManager::getInstance();
        if (off || !Settings::gui().mControllerMenus || !windows->isGuiMode() || gui.isModalAny())
            return false;
        const auto mode = windows->getMode();
        if (mode != MWGui::GM_Scroll && mode != MWGui::GM_Book)
            return false;
        auto* const top = windows->getActiveControllerWindow();
        if (!top || !top->isVisible() || top->getControllerButtons()->mA.empty()) // empty: it is the player's own, nothing to take
            return false;
        if (const auto* const under = gui.getMouseFocusWidget())
        {
            const auto type = under->getTypeName();
            if (type == "ImageButton" || type == "Button" || type == "ScrollBar")
                return false;
        }
        SDL_ControllerButtonEvent cross{};
        cross.type = SDL_CONTROLLERBUTTONDOWN;
        cross.button = SDL_CONTROLLER_BUTTON_A;
        cross.state = SDL_PRESSED;
        return top->onControllerButtonEvent(cross);
    }

""" + line)
    line = """                // Fall through to mouse click
                if (mGamepadGuiCursorEnabled && treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A)
"""
    return once(text, line, """#ifdef __PSL1GHT__
                if (treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A && crossTakes())
                    return true;
#endif
""" + line)


def manager(text):
    line = "    void InputManager::updatePs3GameplayInput(bool disableControls)\n    {\n"
    text = once(text, line, "    bool crossTakes(); // controllermanager.cpp\n\n" + line)
    line = """            menu.swallowRelease = mainMenu && menu.title && OpenMWPS3::Input::consumeMoveTitleConfirm(true);
"""
    return once(text, line, line + """            // Claude (5.39): Cross of the wand in a scroll or a book. T and the Move button go on clicking.
            if (!menu.swallowRelease && moveMenuActive && pointer.ready && OpenMWPS3::Input::movePointerCross)
                menu.swallowRelease = crossTakes();
""")
