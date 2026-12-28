#pragma once

#include "BakedModSettings.hpp"

#include <algorithm>
#include <vector>
#include <MyGUI_Button.h>
#include <MyGUI_EditBox.h>
#include <MyGUI_InputManager.h>
#include <MyGUI_ListBox.h>
#include <MyGUI_RenderManager.h>
#include <MyGUI_ScrollView.h>
#include <components/lua_ui/adapter.hpp>
#include <components/lua_ui/scriptsettings.hpp>
#include <apps/openmw/mwgui/windowbase.hpp>
#include <apps/openmw/mwbase/environment.hpp>
#include <apps/openmw/mwbase/windowmanager.hpp>

namespace MWGui
{
    // Reuses the existing Lua page registry and its live callback-bearing
    // elements. No second script loader or hard-coded list of future mods.
    class Ps3ModConfigDialog final : public WindowModal
    {
    public:
        explicit Ps3ModConfigDialog(MyGUI::Widget* returnFocus)
            : WindowModal("openmw_ps3_mod_config.layout"), mReturnFocus(returnFocus)
        {
            getWidget(mList, "Mods");
            getWidget(mStatus, "Status");
            getWidget(mStart, "Start");
            getWidget(mBack, "Back");
            getWidget(mScroll, "Page");
            mAdapter = mScroll->createWidget<LuaUi::LuaAdapter>(
                "", MyGUI::IntCoord(), MyGUI::Align::Default);
            mAdapter->eventChangeCoord += MyGUI::newDelegate(this, &Ps3ModConfigDialog::resizePage);
            mList->eventListChangePosition += MyGUI::newDelegate(this, &Ps3ModConfigDialog::selectPage);
            mBack->eventMouseButtonClick += MyGUI::newDelegate(this, &Ps3ModConfigDialog::close);
            mStart->eventMouseButtonClick += MyGUI::newDelegate(this, &Ps3ModConfigDialog::toggleBakedMod);
            mStart->setEnabled(false);
            mDisableGamepadCursor = false; // Lua pages may contain pointer-operated controls.
        }

        void onOpen() override
        {
            WindowModal::onOpen();
            const auto size = MyGUI::RenderManager::getInstance().getViewSize();
            onResChange(size.width, size.height);
            refreshPages();
            MWBase::Environment::get().getWindowManager()->setKeyFocusWidget(mList);
        }

        void onClose() override
        {
            mAdapter->detach();
            mPages.clear();
            WindowModal::onClose();
            MWBase::Environment::get().getWindowManager()->setKeyFocusWidget(mReturnFocus);
        }

        bool exit() override { setVisible(false); return true; }

        void onResChange(int width, int height) override
        {
            const int w = std::min(860, std::max(280, width - 32));
            const int h = std::min(520, std::max(240, height - 48));
            mMainWidget->setSize(w, h);
            const int listWidth = std::max(120, w / 3);
            mList->setCoord(16, 48, listWidth, h - 112);
            mScroll->setCoord(listWidth + 32, 48, w - listWidth - 48, h - 112);
            mStatus->setCoord(listWidth + 32, 64, w - listWidth - 64, h - 200);
            mStart->setCoord(listWidth + 32, h - 112, w - listWidth - 64, 32);
            mBack->setCoord(w - 112, h - 48, 96, 32);
            center();
        }

        bool onControllerButtonEvent(const SDL_ControllerButtonEvent& event) override
        {
            auto manager = MWBase::Environment::get().getWindowManager();
            if (event.button == SDL_CONTROLLER_BUTTON_B || event.button == SDL_CONTROLLER_BUTTON_START)
                return exit();
            if (event.button == SDL_CONTROLLER_BUTTON_A)
                manager->injectKeyPress(MyGUI::KeyCode::Space, 0, false);
            else if (event.button == SDL_CONTROLLER_BUTTON_DPAD_UP || event.button == SDL_CONTROLLER_BUTTON_DPAD_DOWN)
            {
                if (MyGUI::InputManager::getInstance().getKeyFocusWidget() == mList)
                {
                    const auto count = mList->getItemCount();
                    if (count)
                    {
                        const auto current = mList->getIndexSelected();
                        const auto next = event.button == SDL_CONTROLLER_BUTTON_DPAD_UP
                            ? (current == 0 || current >= count ? count - 1 : current - 1)
                            : (current >= count ? 0 : (current + 1) % count);
                        mList->setIndexSelected(next);
                        selectPage(mList, next);
                    }
                }
                else
                    manager->injectKeyPress(event.button == SDL_CONTROLLER_BUTTON_DPAD_UP
                        ? MyGUI::KeyCode::ArrowUp : MyGUI::KeyCode::ArrowDown, 0, false);
            }
            else if (event.button == SDL_CONTROLLER_BUTTON_DPAD_LEFT)
                manager->setKeyFocusWidget(mList);
            else if (event.button == SDL_CONTROLLER_BUTTON_DPAD_RIGHT)
                manager->injectKeyPress(MyGUI::KeyCode::Tab, 0, false);
            return true;
        }

    private:
        MyGUI::Widget* mReturnFocus;
        MyGUI::ListBox* mList = nullptr;
        MyGUI::EditBox* mStatus = nullptr;
        MyGUI::Button* mStart = nullptr;
        MyGUI::Button* mBack = nullptr;
        MyGUI::ScrollView* mScroll = nullptr;
        LuaUi::LuaAdapter* mAdapter = nullptr;
        std::vector<LuaUi::ScriptSettingsPage> mPages;
        std::size_t mSelected = MyGUI::ITEM_NONE;
        bool mSaveFailed = false;

        static constexpr std::size_t bakedPageCount = OpenMWPS3::UI::BakedModNames.size();

        void close(MyGUI::Widget*) { exit(); }
        void toggleBakedMod(MyGUI::Widget*)
        {
            if (mSelected == 0 || mSelected > bakedPageCount)
                return;
            auto& settings = OpenMWPS3::UI::bakedModSettings();
            const auto mod = static_cast<OpenMWPS3::UI::BakedMod>(mSelected - 1);
            mSaveFailed = !settings.setRequested(mod, !settings.requested(mod));
            showBakedMod(mod);
        }

        void showBakedMod(OpenMWPS3::UI::BakedMod mod)
        {
            using namespace OpenMWPS3::UI;
            const auto& settings = bakedModSettings();
            const auto index = static_cast<std::size_t>(mod);
            std::string text(BakedModNames[index]);
            text += "\n\n";
            if (!settings.initialized() || !settings.available(mod))
            {
                text += "The packaged files for this mod are not installed.";
                mStart->setCaption("Not installed");
                mStart->setEnabled(false);
            }
            else
            {
                text += settings.active(mod) ? "This start: Enabled.\n" : "This start: Disabled.\n";
                text += settings.requested(mod) ? "Next start: Enabled.\n" : "Next start: Disabled.\n";
                text += settings.pending(mod) ? "Restart OpenMW to apply this change.\n" : "The saved choice is active.\n";
                if (mSaveFailed)
                    text += "Could not save. The previous choice is retained. Try again.\n";
                if (settings.loadStatus() == BakedModLoadStatus::Corrupt)
                    text += "The previous mod settings record was invalid. Defaults were used for this start.\n";
                mStart->setCaption(settings.requested(mod) ? "Disable for next start" : "Enable for next start");
                mStart->setEnabled(true);
                if (mod == BakedMod::PatchForPurists)
                    text += "\nThis controls the Purists master and its asset overrides. Existing saves may require their original mod selection.";
                else if (mod == BakedMod::MorrowindOptimizationPatch)
                    text += "\nMOP meshes remain independently selectable when Atlas is disabled.";
                else if (mod == BakedMod::ProjectAtlas)
                    text += "\nAtlas meshes and textures override MOP when both mods are enabled.";
                else if (mod == BakedMod::LoadingScreensDiversified)
                    text += "\nDisabling this uses the original loading artwork. Other PS3 asset optimizations stay active.";
                else if (mod == BakedMod::SkiesIV)
                    text += "\nReplaces clouds, stars, moon textures and weather particles. Changes apply on restart.";
                else if (mod == BakedMod::BiggerVanillaSkies)
                    text += "\nOverrides matching sky textures. Enable Skies .IV for the intended cloud and night meshes.";
                else
                    text += "\nControls the gamepad menu layout and button hints. Mod Config remains available with either layout.";
            }
            mStatus->setCaption(text);
        }
        void resizePage(MyGUI::Widget*)
        {
            const auto size = mAdapter->getSize();
            mScroll->setCanvasSize(std::max(size.width, mScroll->getWidth() - 16),
                std::max(size.height, mScroll->getHeight() - 16));
        }
        void refreshPages()
        {
            mAdapter->detach();
            mPages.clear();
            mList->removeAllItems();
            mList->addItem("TES3MP");
            for (const auto name : OpenMWPS3::UI::BakedModNames)
                mList->addItem(std::string(name));
            for (std::size_t i = 0; i < LuaUi::scriptSettingsPageCount(); ++i)
            {
                mPages.push_back(LuaUi::scriptSettingsPageAt(i));
                mList->addItem(mPages.back().mName);
            }
            mList->setIndexSelected(0);
            selectPage(mList, 0);
        }
        void selectPage(MyGUI::ListBox*, std::size_t index)
        {
            mSelected = index;
            mSaveFailed = false;
            mAdapter->detach();
            mScroll->setViewOffset(MyGUI::IntPoint(0, 0));
            const bool nativePage = index <= bakedPageCount || index == MyGUI::ITEM_NONE;
            mScroll->setVisible(!nativePage);
            mStatus->setVisible(nativePage);
            mStart->setVisible(nativePage);
            if (index == 0 || index == MyGUI::ITEM_NONE)
            {
                mStart->setEnabled(false);
                mStart->setCaption("Unavailable");
                mStatus->setCaption("TES3MP\n\nMultiplayer integration is still in development. This build does not start a multiplayer session.");
                return;
            }
            if (index <= bakedPageCount)
            {
                showBakedMod(static_cast<OpenMWPS3::UI::BakedMod>(index - 1));
                return;
            }
            const auto pageIndex = index - bakedPageCount - 1;
            // Menu scripts can add/remove pages between opening and selection.
            // Never dispatch a stale index to a different mod's callbacks.
            if (pageIndex >= mPages.size() || pageIndex >= LuaUi::scriptSettingsPageCount())
            {
                refreshPages();
                return;
            }
            const auto page = LuaUi::scriptSettingsPageAt(pageIndex);
            const auto& previous = mPages[pageIndex];
            if (page.mName != previous.mName || page.mElement != previous.mElement)
            {
                refreshPages();
                return;
            }
            LuaUi::attachPageAt(pageIndex, mAdapter);
            resizePage(mAdapter);
        }
    };
}
