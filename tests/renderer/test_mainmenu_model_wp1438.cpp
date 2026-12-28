#include "platform/ps3/ui/MainMenuModel.hpp"
#include <cassert>

using namespace OpenMWPS3::UI;

int main()
{
    auto fresh = mainMenuEntries(false, false, false);
    assert(fresh.size() == 6);
    assert(fresh[0].id == "continue" && !fresh[0].enabled);
    assert(fresh[1].id == "newgame" && fresh[1].enabled);
    assert(fresh[2].id == "loadgame" && !fresh[2].enabled);
    assert(fresh[3].id == "options" && fresh[4].id == "modconfig" && fresh[5].id == "exitgame");
    auto saved = mainMenuEntries(false, true, false);
    assert(saved[0].enabled && saved[2].enabled);
    auto chargen = mainMenuEntries(true, false, false);
    assert(chargen.size() == 6 && chargen[0].id == "return" && chargen[0].enabled);
    auto game = mainMenuEntries(true, true, true);
    assert(game.size() == 7 && game[2].id == "savegame" && game[3].id == "loadgame");
    for (auto [width, height] : {std::pair{640,480}, {848,480}, {1280,720}, {1920,1080}})
        for (bool running : {false, true})
        {
            auto entries = mainMenuEntries(running, true, true);
            auto layout = mainMenuGeometry(width, height, entries.size(), running);
            assert(layout.left >= 0 && layout.left + layout.width <= width);
            assert(layout.top >= 0 && layout.top + layout.rowHeight * entries.size() <= height);
            assert(layout.fontHeight < layout.rowHeight);
            assert(layout.left == (width - layout.width) / 2);
            if (!running)
            {
                assert(layout.top >= height * 64 / 100);
                assert(layout.top + layout.rowHeight * entries.size() <= height * 96 / 100);
                assert(layout.fontHeight <= height / 30);
                assert(layout.rowHeight - layout.fontHeight >= 8);
            }
        }
}
