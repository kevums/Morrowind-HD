"""Layer repeatable exterior streaming over the retained UI/menu candidate."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil

from prepare_ui_qol_wp1437 import replace_once as rep

ROOT = Path(__file__).resolve().parents[1]


def transform(name, text):
    include = '#if defined(__PSL1GHT__)\n#include <platform/ps3/world/ExteriorDrawDistance.hpp>\n#endif\n'
    if name == 'scene.hpp':
        text = include + text
        return rep(text, '            bool mResident = false;',
                   '            bool mResident = false;\n            OpenMWPS3::World::ExteriorInsertRetry mRetry;')
    if name == 'scene.cpp':
        text = include + text
        text = rep(text, '            if (wideScenerySentinel == nullptr)\n                return 0;',
                   '            if (wideScenerySentinel == nullptr)\n                return 1; // Ordinary gameplay follows the distance slider too.')
        text = rep(text, '        std::vector<MWWorld::Ptr> mToInsert;',
                   '        std::vector<MWWorld::Ptr> mToInsert;\n#if defined(__PSL1GHT__)\n        std::vector<MWWorld::Ptr> mFailed;\n#endif')
        text = rep(text, '                    event = "exception";',
                   '                    event = "exception";\n#if defined(__PSL1GHT__)\n                    mFailed.push_back(ptr);\n#endif')
        text = rep(text, '                reference.mResident = resident;',
                   '                reference.mResident = resident;\n                if (resident)\n                    reference.mRetry.reset();')
        text = rep(text, '        if (mPs3ExteriorReferences.empty() || !mCurrentCell || !mCurrentCell->isExterior())',
                   '        for (auto& reference : mPs3ExteriorReferences)\n            reference.mRetry.update(duration);\n        if (mPs3ExteriorReferences.empty() || !mCurrentCell || !mCurrentCell->isExterior())')
        text = rep(text, '        mPs3ExteriorResidencyElapsed += duration;', '''        const float requestedRetirementRadius = OpenMWPS3::World::ExteriorDrawDistance::activation(
            Settings::camera().mViewingDistance, mPs3DistantObjectActivationRadius) + 512.f;
        if (requestedRetirementRadius != mPs3DistantObjectRetirementRadius)
        {
            mPs3DistantObjectRetirementRadius = requestedRetirementRadius;
            mPs3ExteriorResidencyPositionInitialized = false;
            mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds;
        }
        mPs3ExteriorResidencyElapsed += duration;''')
        start = text.index('        const float activationRadius = wideHorizonVisibleScenery')
        end = text.index('        const unsigned int stationaryResidentTarget', start)
        text = text[:start] + '''        const float activationRadius = OpenMWPS3::World::ExteriorDrawDistance::activation(
            Settings::camera().mViewingDistance,
            wideHorizonVisibleScenery || distantStructureTier
                ? mPs3DistantObjectActivationRadius : ps3ExteriorReferenceActivationRadius);
        const float retirementRadius = activationRadius + 512.f;
''' + text[end:]
        text = rep(text, '            if (reference.mResident || !mActiveCells.contains(reference.mCell)',
                   '            if (reference.mResident || !reference.mRetry.ready() || !mActiveCells.contains(reference.mCell)')
        text = rep(text, '            if (!reference.mResident)\n                break;', '''            if (!reference.mResident)
            {
                reference.mRetry.failed();
                const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
                    std::chrono::steady_clock::now() - batchStarted).count();
                if (elapsed >= Streaming::BatchMicroseconds)
                    break;
                continue;
            }''')
        text = rep(text, '                    mPs3ExteriorReferences.push_back({ &cell, ptr, resident && eligible });', '''                    const bool failed = std::find(insertVisitor.mFailed.begin(),
                        insertVisitor.mFailed.end(), ptr) != insertVisitor.mFailed.end();
                    if (failed)
                        removeObjectFromScene(ptr);
                    mPs3ExteriorReferences.push_back({ &cell, ptr, resident && eligible && !failed, {} });''')
        text = rep(text, '''            Log(Debug::Error) << "failed to render '" << ptr.getCellRef().getRefId() << "': " << e.what();
        }
#if defined(__PSL1GHT__)
        setPs3ExteriorReferenceResident(ptr, inserted);''', '''            Log(Debug::Error) << "failed to render '" << ptr.getCellRef().getRefId() << "': " << e.what();
#if defined(__PSL1GHT__)
            // Remove partial render/physics state before a subsequent retry.
            removeObjectFromScene(ptr);
#endif
        }
#if defined(__PSL1GHT__)
        setPs3ExteriorReferenceResident(ptr, inserted);''')
        return text
    if name == 'settingswindow.cpp':
        text = include + text
        return rep(text, '        configureWidgets(mMainWidget, true);', '''#if defined(__PSL1GHT__)
        // Both stock sliders bind to the same persisted Camera setting.
        // Do not advertise a camera distance the bounded streamer cannot fill.
        for (const char* name : {"RenderingDistanceSlider", "LargeRenderingDistanceSlider"})
        {
            MyGUI::ScrollBar* slider;
            getWidget(slider, name);
            slider->setUserString("SettingMin", "2048");
            slider->setUserString("SettingMax", "4096");
            slider->setUserString("SettingValueType", "Float");
            slider->setUserString("SettingLabelCaption", "ViewDistanceValue");
            slider->setScrollRange(2049);
            slider->setScrollPage(128);
        }
        Settings::camera().mViewingDistance.set(
            OpenMWPS3::World::ExteriorDrawDistance::bounded(Settings::camera().mViewingDistance));
#endif
        configureWidgets(mMainWidget, true);''')
    if name == 'renderingmanager.cpp':
        text = include + '#if defined(__PSL1GHT__)\n#include <platform/ps3/renderer/CombinedLoadPerformanceTelemetry.hpp>\n#endif\n' + text
        return rep(text, '        float fogEnd = mFog->getFogEnd(isUnderwater);', '''        float fogEnd = mFog->getFogEnd(isUnderwater);
#if defined(__PSL1GHT__)
        if (!isUnderwater && MWBase::Environment::get().getWorld()->isCellExterior())
            OpenMWPS3::World::ExteriorDrawDistance::constrainFog(
                OpenMWPS3::World::ExteriorDrawDistance::activation(Settings::camera().mViewingDistance,
                    4096.f * OpenMWPS3::Renderer::combinedLoadQualityDirectives().distantObjectPercent / 100.f),
                fogStart, fogEnd);
#endif''')
    raise ValueError(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'prior', 'baseline', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text())
    shutil.copytree(args.prior, args.output)
    patch = []
    inputs = {}
    for relative in ('apps/openmw/mwworld/scene.cpp', 'apps/openmw/mwworld/scene.hpp',
                     'apps/openmw/mwgui/settingswindow.cpp', 'apps/openmw/mwrender/renderingmanager.cpp'):
        original = args.source / relative
        retained = baseline['engine_applied_copies'].get(str(original))
        source = Path(retained['path']) if retained else original
        if retained:
            assert hashlib.sha256(source.read_bytes()).hexdigest() == retained['sha256']
        old = source.read_text()
        new = transform(source.name, old)
        dest = args.output / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(new)
        inputs[relative] = dict(path=str(source), sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        patch.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                        fromfile='a/' + relative, tofile='b/' + relative))
    helper = Path('platform/ps3/world/ExteriorDrawDistance.hpp')
    shutil.copyfile(ROOT / helper, args.output / helper)
    (args.output / 'wp1439-draw-distance.patch').write_text(''.join(patch))
    (args.output / 'wp1439-inputs.json').write_text(json.dumps(inputs, indent=2) + '\n')


if __name__ == '__main__':
    main()
