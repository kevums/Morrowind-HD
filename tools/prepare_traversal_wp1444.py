"""Prepare a coherent traversal candidate over the delivered WP1443 sources."""
from pathlib import Path
import hashlib
import json
import shutil
import difflib

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
SOURCE = ART / 'wp1444-traversal-source-v5'


def main():
    assert not SOURCE.exists()
    shutil.copytree(ART / 'wp1443-revisit-source-v2', SOURCE)
    originals = {}

    def read(name):
        originals[name] = (SOURCE / name).read_text()
        return originals[name]

    def write(name, value):
        (SOURCE / name).write_text(value)

    def replace(s, old, new):
        assert s.count(old) == 1, old
        return s.replace(old, new)

    name = 'apps/openmw/mwworld/scene.hpp'
    s = read(name)
    s = replace(s, '            OpenMWPS3::World::ExteriorInsertRetry mRetry;',
        '            OpenMWPS3::World::ExteriorInsertRetry mRetry;\n'
        '            bool mVisualOnly = false;\n            float mBoundsRadius = 0.f;')
    write(name, s)

    name = 'apps/openmw/mwworld/scene.cpp'
    s = read(name)
    s = s.replace('#include <platform/ps3/world/ExteriorWorkingSet.hpp>',
        '#include <platform/ps3/world/ExteriorTraversal.hpp>')
    s = replace(s, 'MWPhysics::PhysicsSystem& physics, MWRender::RenderingManager& rendering)\n',
        'MWPhysics::PhysicsSystem& physics, MWRender::RenderingManager& rendering, bool visualOnly = false)\n')
    s = replace(s, '        if (!model.empty())\n        {\n            ptr.getClass().insertObject',
        '        if (!model.empty() && !visualOnly)\n        {\n            ptr.getClass().insertObject')
    a = s.index('    void Scene::updatePs3ExteriorReferenceResidency(float duration)')
    b = s.index('\n    void Scene::', a + 10)
    s = s[:a] + (ROOT / 'overlays/openmw-0.51.0/wp1444-traversal-update.cpp.inc').read_text().rstrip() + '\n' + s[b:]
    s = replace(s, '                reference.mResident = resident;',
        '                reference.mResident = resident;\n                reference.mVisualOnly = false;')
    s = replace(s, '        mRendering.scaleObject(ptr, scaleVec);',
        '''        // Markers and references with no visible model legitimately have
        // no scene node. Physics scaling remains independent of visibility.
        if (ptr.getRefData().getBaseNode())
            mRendering.scaleObject(ptr, scaleVec);''')
    # Script-driven activation can also promote a previously visual-only static.
    # Lua membership follows scene membership; changing collision does not emit
    # duplicate add/remove events.
    a = s.index('    void Scene::addObjectToScene(')
    b = s.index('\n    void Scene::removeObjectFromScene(', a)
    part = s[a:b]
    part = replace(part, '            addObject(ptr, mWorld, mPagedRefs, *mPhysics, mRendering);',
        '''#if defined(__PSL1GHT__)
            const bool visualOnly = std::any_of(mPs3ExteriorReferences.begin(), mPs3ExteriorReferences.end(),
                [&](const Ps3ExteriorReferenceResidency& ref) { return ref.mPtr.mRef == ptr.mRef && ref.mVisualOnly; });
            if (visualOnly)
            {
                const auto model = getModel(ptr);
                if (!model.empty())
                    ptr.getClass().insertObject(ptr, model, makeDirectNodeRotation(ptr), *mPhysics);
            }
            else
#endif
                addObject(ptr, mWorld, mPagedRefs, *mPhysics, mRendering);''')
    part = replace(part, '            mWorld.scaleObject(ptr, ptr.getCellRef().getScale());',
        '''#if defined(__PSL1GHT__)
            updateObjectScale(ptr);
#else
            mWorld.scaleObject(ptr, ptr.getCellRef().getScale());
#endif''')
    s = s[:a] + part + s[b:]
    # Prevent the grid hysteresis from leaving the preparation band outside the 3x3 grid.
    s = replace(s, 'ps3ExteriorActiveGridRadius == 0 ? 0.0F : mCellLoadingThreshold;',
        'ps3ExteriorActiveGridRadius == 0 ? 0.0F : std::min(mCellLoadingThreshold, 512.f);')
    write(name, s)

    name = 'apps/openmw/mwrender/renderingmanager.cpp'
    s = read(name).replace('#include <platform/ps3/world/ExteriorWorkingSet.hpp>',
        '#include <platform/ps3/world/ExteriorTraversal.hpp>')
    a = s.index('            OpenMWPS3::World::ExteriorWorkingSet::constrainFog(')
    b = s.index('                fogStart, fogEnd);', a) + len('                fogStart, fogEnd);')
    s = s[:a] + '''            OpenMWPS3::World::ExteriorTraversal::fog(
                Settings::camera().mViewingDistance, fogStart, fogEnd);''' + s[b:]
    s = replace(s, '''        const float bounded = scale < 0.5f ? 0.5f
            : scale > 1.f ? 1.f : scale;''', '''        // The persisted viewing distance also owns the terrain/fog boundary.
        // Quality adjustments may reduce other costs, but cannot expose an empty
        // terrain ring inside the distance selected in the menu.
        static_cast<void>(scale);
        const float bounded = 1.f;''')
    write(name, s)

    name = 'apps/openmw/mwgui/settingswindow.cpp'
    s = read(name).replace('#include <platform/ps3/world/ExteriorDrawDistance.hpp>',
        '#include <platform/ps3/world/ExteriorTraversal.hpp>')
    s = s.replace('slider->setUserString("SettingMax", "4096");', 'slider->setUserString("SettingMax", "6144");')
    s = s.replace('slider->setScrollRange(2049);', 'slider->setScrollRange(4097);')
    s = s.replace('OpenMWPS3::World::ExteriorDrawDistance::bounded(', 'OpenMWPS3::World::ExteriorTraversal::distance(')
    s = s.replace('#include <MyGUI_Gui.h>', '#include <MyGUI_Gui.h>\n#include <MyGUI_InputManager.h>\n#include <MyGUI_TabItem.h>')
    s = replace(s, '        mControllerButtons.mLStick = "#{Interface:Mouse}";',
        '''        mControllerButtons.mLStick = "#{Interface:Mouse}";
#if defined(__PSL1GHT__)
        mControllerButtons.mX = "Draw Distance";
#endif''')
    s = replace(s, '            textBox->setCaption(labelCaption);',
        '''#if defined(__PSL1GHT__)
            if (scroller->getUserString("SettingCategory") == "Camera"
                && scroller->getUserString("SettingName") == "viewing distance")
                labelCaption = "Draw distance: " + std::to_string(static_cast<int>(
                    OpenMWPS3::World::ExteriorTraversal::distance(Settings::camera().mViewingDistance)))
                    + " (D-pad Left/Right)";
#endif
            textBox->setCaption(labelCaption);''')
    s = replace(s, '''    bool SettingsWindow::onControllerButtonEvent(const SDL_ControllerButtonEvent& arg)
    {
        if (arg.button == SDL_CONTROLLER_BUTTON_B)''',
        '''    bool SettingsWindow::onControllerButtonEvent(const SDL_ControllerButtonEvent& arg)
    {
#if defined(__PSL1GHT__)
        MyGUI::ScrollBar* distanceSlider;
        getWidget(distanceSlider, "RenderingDistanceSlider");
        if (!distanceSlider->getVisible())
            getWidget(distanceSlider, "LargeRenderingDistanceSlider");
        if (arg.button == SDL_CONTROLLER_BUTTON_X)
        {
            // Open the existing slider through its actual tab ancestry; this
            // also works when the player entered another settings category.
            for (MyGUI::Widget* parent = distanceSlider->getParent(); parent; parent = parent->getParent())
                if (auto item = parent->castType<MyGUI::TabItem>(false))
                    if (auto tabs = item->getParent()->castType<MyGUI::TabControl>(false))
                        tabs->setItemSelected(item);
            MyGUI::InputManager::getInstance().setKeyFocusWidget(distanceSlider);
            MWBase::Environment::get().getWindowManager()->playSound(ESM::RefId::stringRefId("Menu Click"));
            return true;
        }
        bool distanceVisible = true;
        for (MyGUI::Widget* widget = distanceSlider; widget; widget = widget->getParent())
            distanceVisible = distanceVisible && widget->getVisible();
        if (distanceVisible && MyGUI::InputManager::getInstance().getKeyFocusWidget() == distanceSlider
            && (arg.button == SDL_CONTROLLER_BUTTON_DPAD_LEFT || arg.button == SDL_CONTROLLER_BUTTON_DPAD_RIGHT))
        {
            const int direction = arg.button == SDL_CONTROLLER_BUTTON_DPAD_RIGHT ? 1 : -1;
            const int position = std::clamp(static_cast<int>(distanceSlider->getScrollPosition()) + direction * 128,
                0, static_cast<int>(distanceSlider->getScrollRange()) - 1);
            distanceSlider->setScrollPosition(position);
            onSliderChangePosition(distanceSlider, position);
            return true;
        }
#endif
        if (arg.button == SDL_CONTROLLER_BUTTON_B)''')
    write(name, s)

    name = 'platform/ps3/osg/OsgNativeResourceSink.hpp'
    s = read(name)
    a = s.index('        struct GeometryEntry')
    b = s.index('        struct TextureEntry', a)
    s = s[:a] + s[a:b].replace('osg::ref_ptr<', 'osg::observer_ptr<') + s[b:]
    write(name, s)
    name = 'platform/ps3/osg/OsgNativeResourceSink.cpp'
    s = read(name)
    s = replace(s, '''            if (!entry.geometry.valid() && destination == nullptr)
                destination = &entry;''', '''            if (!entry.geometry.valid())
            {
                if (entry.handle != InvalidNativeResource)
                {
                    mBackend.releaseGeometry(entry.handle);
                    mStats.residentGeometryBytes -= std::min(mStats.residentGeometryBytes, entry.nativeBytes);
                    --mStats.geometryResidents;
                    ++mStats.geometryInvalidations;
                    entry = {};
                }
                if (destination == nullptr) destination = &entry;
            }''')
    write(name, s)
    header = 'platform/ps3/world/ExteriorTraversal.hpp'
    shutil.copyfile(ROOT / header, SOURCE / header)
    patch = ''.join(''.join(difflib.unified_diff(old.splitlines(True), (SOURCE / name).read_text().splitlines(True),
        fromfile='a/' + name, tofile='b/' + name)) for name, old in originals.items())
    (ROOT / 'overlays/openmw-0.51.0/wp1444-traversal.patch').write_text(patch)
    (SOURCE / 'wp1444-source.json').write_text(json.dumps({name: hashlib.sha256((SOURCE/name).read_bytes()).hexdigest()
        for name in [*originals, header]}, indent=2) + '\n')


if __name__ == '__main__':
    main()
