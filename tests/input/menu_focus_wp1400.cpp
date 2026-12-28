#include <array>
#include <cassert>
#include <iostream>
#include <map>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace MyGUI
{
    struct Widget { bool visible = true; std::string id; bool getVisible() const { return visible; } };
    enum class KeyCode { Space, Escape };
    struct InputManager
    {
        Widget* focus = nullptr;
        static InputManager& getInstance() { static InputManager value; return value; }
        Widget* getKeyFocusWidget() const { return focus; }
    };
}
namespace Gui { using ImageButton = MyGUI::Widget; }
namespace Debug { enum Level { Warning }; }
struct TestLog { template <typename T> TestLog& operator<<(const T&) { return *this; } };
TestLog Log(Debug::Level) { return {}; }
enum { SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_B, SDL_CONTROLLER_BUTTON_START,
       SDL_CONTROLLER_BUTTON_DPAD_UP, SDL_CONTROLLER_BUTTON_DPAD_DOWN };
struct SDL_ControllerButtonEvent { int button; };
namespace MWBase
{
    struct WindowManager
    {
        std::string activated;
        unsigned focusWrites = 0;
        void setKeyFocusWidget(MyGUI::Widget* widget)
        { MyGUI::InputManager::getInstance().focus = widget; ++focusWrites; }
        void injectKeyPress(MyGUI::KeyCode key, unsigned, bool)
        {
            auto* focus = MyGUI::InputManager::getInstance().getKeyFocusWidget();
            if (key == MyGUI::KeyCode::Space && focus && focus->visible) activated = focus->id;
            if (key == MyGUI::KeyCode::Escape) activated = "escape";
        }
    };
    struct Environment
    {
        WindowManager manager;
        static Environment& get() { static Environment value; return value; }
        WindowManager* getWindowManager() { return &manager; }
    };
}
namespace MWGui
{
    struct MainMenu
    {
        std::map<std::string, Gui::ImageButton*, std::less<>> mButtons;
        std::string mPs3ControllerFocus;
        void onButtonClicked(MyGUI::Widget* widget)
        { MWBase::Environment::get().manager.activated = widget->id; }
        bool onControllerButtonEvent(const SDL_ControllerButtonEvent& arg);
    };
#include WP1400_CONTROLLER_BODY
}

int main(int argc, char** argv)
{
    assert(argc == 2);
    const bool candidate = std::string(argv[1]) == "candidate";
    MWGui::MainMenu menu;
    const std::array<std::string, 7> names = { "return", "newgame", "savegame", "loadgame", "options", "credits", "exitgame" };
    std::array<Gui::ImageButton, 7> buttons;
    for (std::size_t i = 0; i < names.size(); ++i) { buttons[i].id = names[i]; menu.mButtons[names[i]] = &buttons[i]; }
    auto& manager = MWBase::Environment::get().manager;
    auto setFocus = [&](std::string_view name) { manager.setKeyFocusWidget(menu.mButtons.at(std::string(name))); };
    auto focused = [&]() { auto* p = MyGUI::InputManager::getInstance().focus; return p ? p->id : "null"; };
    auto press = [&](int b) { assert(menu.onControllerButtonEvent({b})); };
    unsigned scenarios = 0;

    // Restoring Save after a modal/pause must not navigate from the stale Return seed.
    buttons[5].visible = false;
    menu.mPs3ControllerFocus = "return"; setFocus("savegame");
    press(SDL_CONTROLLER_BUTTON_A); assert(manager.activated == "savegame");
    press(SDL_CONTROLLER_BUTTON_DPAD_DOWN);
    assert(focused() == (candidate ? "loadgame" : "newgame"));
    press(SDL_CONTROLLER_BUTTON_A); assert(manager.activated == focused()); ++scenarios;

    menu.mPs3ControllerFocus = "return"; setFocus("loadgame");
    press(SDL_CONTROLLER_BUTTON_DPAD_UP);
    assert(focused() == (candidate ? "savegame" : "exitgame")); ++scenarios;

    // Repeated keyboard/modal focus changes remain authoritative before each D-pad input.
    const std::array<std::string, 6> pause = { "return", "newgame", "savegame", "loadgame", "options", "exitgame" };
    for (std::size_t i = 0; i < pause.size(); ++i)
    {
        for (int direction : { -1, 1 })
        {
            menu.mPs3ControllerFocus = candidate ? "credits" : pause[i];
            setFocus(pause[i]);
            press(direction > 0 ? SDL_CONTROLLER_BUTTON_DPAD_DOWN : SDL_CONTROLLER_BUTTON_DPAD_UP);
            assert(focused() == pause[(i + pause.size() + direction) % pause.size()]);
            press(SDL_CONTROLLER_BUTTON_A); assert(manager.activated == focused()); ++scenarios;
        }
    }
    // Title menu contains no Return/Save, with or without an available savegame.
    buttons[0].visible = buttons[2].visible = false; buttons[5].visible = true;
    for (bool hasSave : {false, true})
    {
        buttons[3].visible = hasSave;
        menu.mPs3ControllerFocus = hasSave ? "loadgame" : "newgame";
        setFocus(menu.mPs3ControllerFocus);
        press(SDL_CONTROLLER_BUTTON_DPAD_DOWN);
        assert(focused() == "options"); ++scenarios;
    }
    // Absent or now-hidden focus falls back to the first/last visible button.
    for (int direction : {-1, 1})
    {
        menu.mPs3ControllerFocus = "missing";
        manager.setKeyFocusWidget(nullptr);
        press(direction > 0 ? SDL_CONTROLLER_BUTTON_DPAD_DOWN : SDL_CONTROLLER_BUTTON_DPAD_UP);
        assert(focused() == (direction > 0 ? "newgame" : "exitgame")); ++scenarios;
    }
    for (auto& b : buttons) b.visible = false;
    auto writes = manager.focusWrites;
    press(SDL_CONTROLLER_BUTTON_DPAD_DOWN); press(SDL_CONTROLLER_BUTTON_DPAD_UP);
    assert(manager.focusWrites == writes); ++scenarios;
    buttons[4].visible = true; menu.mPs3ControllerFocus = "options"; setFocus("options");
    press(SDL_CONTROLLER_BUTTON_DPAD_DOWN); press(SDL_CONTROLLER_BUTTON_DPAD_UP);
    assert(focused() == "options"); ++scenarios;
    buttons[0].visible = true;
    press(SDL_CONTROLLER_BUTTON_B); assert(manager.activated == "return");
    press(SDL_CONTROLLER_BUTTON_START); assert(manager.activated == "return"); ++scenarios;
    buttons[0].visible = false;
    press(SDL_CONTROLLER_BUTTON_B); assert(manager.activated == "escape"); ++scenarios;
    std::cout << "WP1400_MENU_FOCUS_HOST_PASS variant=" << argv[1] << " scenarios=" << scenarios << '\n';
}
