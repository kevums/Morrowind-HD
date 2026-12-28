"""Generate the PS3 UI overlay and reviewable sources from an applied source tree."""
import argparse
import difflib
import json
from pathlib import Path
import shutil
import subprocess


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one source anchor: {old[:100]}")
    return text.replace(old, new, 1)


def transform(name, text):
    if name.endswith('windowmanagerimp.cpp'):
        text = replace_once(text, '#include <MyGUI_PointerManager.h>', '''#include <MyGUI_PointerManager.h>
#if defined(__PSL1GHT__)
#include <MyGUI_ComboBox.h>
#include <platform/ps3/renderer/NativeUiCursorImage.hpp>
#endif''')
        text = replace_once(text, '        mCursorManager->cursorChanged(name);', '''        mCursorManager->cursorChanged(name);
#if defined(__PSL1GHT__)
        OpenMWPS3::Renderer::selectNativeUiCursorImage(name);
#endif''')
        text = replace_once(text, '                // everything looks good, send it to the cursor manager', '''#if defined(__PSL1GHT__)
                const auto size = imgSetPointer->getSize();
                const auto hotspot = imgSetPointer->getHotSpot();
                OpenMWPS3::Renderer::registerNativeUiCursorImage(
                    imgSetPointer->getResourceName(), size.width, size.height,
                    hotspot.left, hotspot.top, imgSetPointer->getRotation(), image->s(), image->t(),
                    [&image](int x, int y) {
                        const auto color = image->getColor(x, y);
                        const auto byte = [](float value) {
                            return static_cast<std::uint32_t>(std::clamp(value, 0.f, 1.f) * 255.f + 0.5f);
                        };
                        return (byte(color.a()) << 24) | (byte(color.r()) << 16)
                            | (byte(color.g()) << 8) | byte(color.b());
                    });
                continue; // The PS3 cursor is drawn by the native UI bridge.
#endif
                // everything looks good, send it to the cursor manager''')
        text = replace_once(text, '        // The SDL_IsTextInputActive() check helps to avoid duplicate calls in SDL2.', '''#if defined(__PSL1GHT__)
        // ComboBox derives from EditBox, including list-only option selectors.
        // Check ancestors too: skins may put keyboard focus on a child edit.
        if (capturesInput)
        {
            for (MyGUI::Widget* current = widget; current; current = current->getParent())
            {
                if (!current->getEnabled() || !current->getVisible())
                    capturesInput = false;
                if (auto* edit = current->castType<MyGUI::EditBox>(false))
                    if (edit->getEditReadOnly())
                        capturesInput = false;
                if (auto* combo = current->castType<MyGUI::ComboBox>(false))
                    if (combo->getComboModeDrop())
                        capturesInput = false;
            }
        }
#endif

        // The SDL_IsTextInputActive() check helps to avoid duplicate calls in SDL2.''')
    elif name.endswith('backgroundimage.hpp'):
        text = replace_once(text, '        void setSize(const MyGUI::IntSize& value) override;', '''        // An owned texture lets loading screens replace artwork without
        // retaining every wallpaper in MyGUI's named-texture cache.
        void setBackgroundTexture(MyGUI::ITexture* texture, bool fixedRatio, bool stretch)
        {
            setBackgroundImage({}, fixedRatio, stretch);
            if (mChild)
                mChild->setRenderItemTexture(texture);
            else
                setRenderItemTexture(texture);
        }

        void setSize(const MyGUI::IntSize& value) override;''')
    else:
        text = replace_once(text, '#include <components/resource/resourcesystem.hpp>', '''#include <components/resource/resourcesystem.hpp>
#if defined(__PSL1GHT__)
#include <components/resource/imagemanager.hpp>
#endif''')
        text = replace_once(text, '        mShowWallpaper = MWBase::Environment::get().getStateManager()->getState() == MWBase::StateManager::State_NoGame;', '''#if defined(__PSL1GHT__)
        // Native RSX UI does not consume OSG framebuffer-copy textures.
        // Use the owned splash artwork for area transitions as well as startup.
        mShowWallpaper = true;
#else
        mShowWallpaper = MWBase::Environment::get().getStateManager()->getState() == MWBase::StateManager::State_NoGame;
#endif''')
        text = replace_once(text, '        if (mShowWallpaper)\n        {\n            changeWallpaper();', '        if (mShowWallpaper)\n        {\n            changeWallpaper();\n            mLastWallpaperChangeTime = mTimer.time_m();')
        text = replace_once(text, '            mSplashImage->setBackgroundImage(randomSplash, true, Settings::gui().mStretchMenuBackground);', '''#if defined(__PSL1GHT__)
            // Use a short-lived image manager and one owned texture. Rotating
            // wallpapers must not accumulate in the world or MyGUI caches.
            Resource::ImageManager images(mResourceSystem->getVFS(), 0.0);
            auto image = images.getImage(VFS::Path::Normalized(randomSplash));
            if (!mTexture)
            {
                mTexture = new osg::Texture2D(image);
                mTexture->setTextureSize(image->s(), image->t());
                mTexture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR);
                mTexture->setFilter(osg::Texture::MAG_FILTER, osg::Texture::LINEAR);
                mTexture->setWrap(osg::Texture::WRAP_S, osg::Texture::CLAMP_TO_EDGE);
                mTexture->setWrap(osg::Texture::WRAP_T, osg::Texture::CLAMP_TO_EDGE);
                mGuiTexture = std::make_unique<MyGUIPlatform::OSGTexture>(mTexture);
            }
            else
                mTexture->setImage(image);
            mSplashImage->setBackgroundTexture(mGuiTexture.get(), true, Settings::gui().mStretchMenuBackground);
#else
            mSplashImage->setBackgroundImage(randomSplash, true, Settings::gui().mStretchMenuBackground);
#endif''')
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--baseline', type=Path, help='Retained native candidate identity, when preparing a hardware successor')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    patches = []
    baseline = json.loads(args.baseline.read_text()) if args.baseline else {}
    for name in ('windowmanagerimp.cpp', 'loadingscreen.cpp', 'backgroundimage.hpp'):
        relative = 'apps/openmw/mwgui/' + name
        source = args.source / relative
        retained = baseline.get('engine_applied_copies', {}).get(str(source))
        if retained:
            import hashlib
            source = Path(retained['path'])
            if hashlib.sha256(source.read_bytes()).hexdigest() != retained['sha256']:
                raise ValueError(f'Retained source hash mismatch: {source}')
        old = source.read_text()
        new = transform(name, old)
        destination = args.output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(new)
        patches.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                           fromfile='a/' + relative, tofile='b/' + relative))
    (args.output / 'wp1437-ps3-ui-qol.patch').write_text(''.join(patches))
    if baseline:
        root = Path(__file__).resolve().parents[1]
        # Mirror headers so quote includes consistently see the selected UI ABI,
        # without replacing the parked production headers or source files.
        for source in (root / 'platform').rglob('*.hpp'):
            destination = args.output / source.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        for name, retained in baseline['retained_root_controls'].items():
            destination = args.output / Path(name).relative_to(root)
            source = Path(retained['path'])
            import hashlib
            if hashlib.sha256(source.read_bytes()).hexdigest() != retained['sha256']:
                raise ValueError(f'Retained platform hash mismatch: {source}')
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        patch = root / 'overlays/openmw-0.51.0/wp1437-native-cursor.patch'
        command = ['git', 'apply', '--unsafe-paths', '--directory', str(args.output.resolve())]
        subprocess.run(command + ['--check', str(patch)], cwd=root, check=True)
        subprocess.run(command + [str(patch)], cwd=root, check=True)


if __name__ == '__main__':
    main()
