#pragma once
#include <algorithm>
#include <string>
#include <vector>

namespace OpenMWPS3::UI
{
    struct MenuEntry { std::string id; std::string caption; bool enabled = true; };

    inline std::vector<MenuEntry> mainMenuEntries(bool running, bool hasSaves, bool canSave)
    {
        std::vector<MenuEntry> result{
            {running ? "return" : "continue", "Continue", running || hasSaves},
            {"newgame", "New"}};
        if (running && canSave)
            result.push_back({"savegame", "Save"});
        result.push_back({"loadgame", "Load", hasSaves});
        result.push_back({"options", "Options"});
        result.push_back({"modconfig", "Mod Config"});
        result.push_back({"exitgame", "Exit"});
        return result;
    }

    struct MenuGeometry { int left, top, width, rowHeight, fontHeight; };
    inline MenuGeometry mainMenuGeometry(int width, int height, int rows, bool running)
    {
        // The authored title artwork reaches roughly 60% down the screen.
        // Reserve a gap below it, and fit all six entries above the bottom safe area.
        const int available = running ? height - 32 : height * 32 / 100;
        const int row = std::max(1, std::min(height / 20, available / std::max(1, rows)));
        const int boxWidth = std::max(1, std::min(420, width - 32));
        const int top = running ? (height - rows * row) / 2 : height * 64 / 100;
        return {(width - boxWidth) / 2, std::max(0, top), boxWidth, row, std::max(12, row * 3 / 5)};
    }
}
