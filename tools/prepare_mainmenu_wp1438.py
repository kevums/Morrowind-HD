"""Layer the PS3 main menu and Lua Mod Config over the WP1437 UI candidate."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil

from prepare_ui_qol_wp1437 import replace_once

ROOT = Path(__file__).resolve().parents[1]

NATIVE_MENU = '''
        using namespace OpenMWPS3::UI;
        setCoord(0, 0, mWidth, mHeight);
        if (!mButtonBox)
            mButtonBox = mMainWidget->createWidget<MyGUI::Widget>(
                {}, MyGUI::IntCoord(), MyGUI::Align::Default);
        auto stateManager = MWBase::Environment::get().getStateManager();
        const bool running = stateManager->getState() == MWBase::StateManager::State_Running;
        const bool canSave = running
            && MWBase::Environment::get().getWorld()->getGlobalInt(MWWorld::Globals::sCharGenState) == -1
            && MWBase::Environment::get().getWindowManager()->isSavingAllowed();
        const auto entries = mainMenuEntries(running, ps3LatestSave().second != nullptr, canSave);
        const auto geometry = mainMenuGeometry(mWidth, mHeight, static_cast<int>(entries.size()), running);
        mVersionText->setVisible(!running);
        for (const char* id : {"return", "continue", "newgame", "savegame", "loadgame", "options", "modconfig", "exitgame"})
        {
            if (mButtons.find(id) == mButtons.end())
            {
                auto* button = mButtonBox->createWidget<MyGUI::Button>(
                    "MW_PS3_MainMenuButton", MyGUI::IntCoord(), MyGUI::Align::Default);
                button->setUserData(std::string(id));
                button->eventMouseButtonClick += MyGUI::newDelegate(this, &MainMenu::onButtonClicked);
                mButtons.emplace(id, button);
            }
            mButtons.at(id)->setVisible(false);
        }
        int row = 0;
        for (const auto& entry : entries)
        {
            auto* button = mButtons.at(entry.id);
            button->setCaption(entry.caption);
            button->setEnabled(entry.enabled);
            button->setFontHeight(geometry.fontHeight);
            button->setCoord(0, row++ * geometry.rowHeight, geometry.width, geometry.rowHeight);
            button->setVisible(true);
        }
        mButtonBox->setCoord(geometry.left, geometry.top, geometry.width, row * geometry.rowHeight);
        mPs3ControllerFocus = running ? "return" : (mButtons.at("continue")->getEnabled() ? "continue" : "newgame");
'''


def transform_header(text):
    return replace_once(text, '        std::map<std::string, Gui::ImageButton*, std::less<>> mButtons;', '''#if defined(__PSL1GHT__)
        std::map<std::string, MyGUI::Button*, std::less<>> mButtons;
        std::unique_ptr<WindowModal> mModConfigDialog;
#else
        std::map<std::string, Gui::ImageButton*, std::less<>> mButtons;
#endif''')


def transform_source(text):
    text = replace_once(text, '#include "mainmenu.hpp"', '''#include "mainmenu.hpp"
#if defined(__PSL1GHT__)
#include <MyGUI_ResourceManager.h>
#include <platform/ps3/ui/ModConfigDialog.hpp>
#include <platform/ps3/ui/MainMenuModel.hpp>
#include "../mwstate/character.hpp"
#endif''')
    text = replace_once(text, '    void MenuVideo::run()', '''#if defined(__PSL1GHT__)
    static std::pair<const MWState::Character*, const MWState::Slot*> ps3LatestSave()
    {
        auto manager = MWBase::Environment::get().getStateManager();
        std::pair<const MWState::Character*, const MWState::Slot*> latest{};
        for (auto character = manager->characterBegin(); character != manager->characterEnd(); ++character)
            for (auto slot = character->begin(); slot != character->end(); ++slot)
                if (!latest.second || slot->mTimeStamp > latest.second->mTimeStamp)
                    latest = {&*character, &*slot};
        return latest;
    }
#endif

    void MenuVideo::run()''')
    text = replace_once(text, '        getWidget(mVersionText, "VersionText");', '''#if defined(__PSL1GHT__)
        MyGUI::ResourceManager::getInstance().load("openmw_ps3_menu.skin.xml");
#endif
        getWidget(mVersionText, "VersionText");''')
    text = replace_once(text, '        mHeight = h;\n\n        updateMenu();', '''        mHeight = h;
#if defined(__PSL1GHT__)
        if (mModConfigDialog && mModConfigDialog->isVisible())
            mModConfigDialog->onResChange(w, h);
#endif

        updateMenu();''')
    text = replace_once(text, '    void MainMenu::setVisible(bool visible)\n    {', '''    void MainMenu::setVisible(bool visible)
    {
#if defined(__PSL1GHT__)
        if (!visible && mModConfigDialog && mModConfigDialog->isVisible())
            mModConfigDialog->setVisible(false);
#endif''')
    old = '''                if (mButtons["loadgame"]->getVisible())
                    MWBase::Environment::get().getWindowManager()->setKeyFocusWidget(mButtons["loadgame"]);'''
    text = replace_once(text, old, '''#if defined(__PSL1GHT__)
                if (mButtons["continue"]->getEnabled())
                    MWBase::Environment::get().getWindowManager()->setKeyFocusWidget(mButtons["continue"]);
#else
''' + old + '''
#endif''')
    text = replace_once(text, '        if (name == "return")', '''#if defined(__PSL1GHT__)
        if (name == "modconfig")
        {
            if (winMgr->isSettingsWindowVisible())
                winMgr->toggleSettingsWindow();
            if (!mModConfigDialog)
                mModConfigDialog = std::make_unique<Ps3ModConfigDialog>(sender);
            mModConfigDialog->setVisible(true);
            return;
        }
        if (name == "continue")
        {
            const auto [character, slot] = ps3LatestSave();
            if (slot)
                MWBase::Environment::get().getStateManager()->requestLoad(character, slot->mPath);
            return;
        }
#endif
        if (name == "return")''')
    text = replace_once(text, 'std::vector<std::pair<std::string_view, Gui::ImageButton*>> visible;',
        'std::vector<std::pair<std::string_view, MyGUI::Button*>> visible;')
    text = replace_once(text, '''                "return", "newgame", "savegame", "loadgame", "options", "credits", "exitgame"''',
        '''                "return", "continue", "newgame", "savegame", "loadgame", "options", "modconfig", "exitgame"''')
    text = replace_once(text, 'if (it != mButtons.end() && it->second->getVisible())',
        'if (it != mButtons.end() && it->second->getVisible() && it->second->getEnabled())')
    marker = '    void MainMenu::updateMenu()\n    {'
    prefix, body = text.split(marker)
    assert body.endswith('    }\n}\n')
    return prefix + marker + '\n#if defined(__PSL1GHT__)\n' + NATIVE_MENU + '#else' + body[:-8] + '#endif\n    }\n}\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('prior', type=Path)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text())
    shutil.copytree(args.prior, args.output)
    patches = []
    for name, transform in [('mainmenu.hpp', transform_header), ('mainmenu.cpp', transform_source)]:
        relative = 'apps/openmw/mwgui/' + name
        original = args.source / relative
        retained = baseline['engine_applied_copies'].get(str(original))
        if retained:
            original = Path(retained['path'])
            assert hashlib.sha256(original.read_bytes()).hexdigest() == retained['sha256']
        before = original.read_text()
        after = transform(before)
        (args.output / relative).write_text(after)
        patches.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
            fromfile='a/' + relative, tofile='b/' + relative))
    (args.output / 'wp1438-ps3-main-menu.patch').write_text(''.join(patches))
    for header in (ROOT / 'platform/ps3/ui').glob('*.hpp'):
        destination = args.output / header.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(header, destination)
    resources = args.output / 'payload/USRDIR/openmw/resources/vfs/mygui'
    resources.mkdir(parents=True)
    for asset in (ROOT / 'config/ui-wp1438').iterdir():
        shutil.copyfile(asset, resources / asset.name)


if __name__ == '__main__':
    main()
