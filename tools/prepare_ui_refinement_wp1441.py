"""Apply the UI refinement on top of the complete, retained WP1440 source."""
import shutil
import subprocess
from build_ui_streaming_hardware_wp1440 import ROOT, ART

def main():
    source = ART / 'wp1441-ui-refinement-source-v1'
    assert not source.exists(), 'Choose a fresh candidate; never replace a compiled tree'
    shutil.copytree(ART / 'wp1440-ui-streaming-source-v1', source)
    for name in ('platform/ps3/ui/MainMenuModel.hpp', 'platform/ps3/osg/OsgCursorImage.hpp'):
        shutil.copyfile(ROOT / name, source / name)
    patch = ROOT / 'overlays/openmw-0.51.0/wp1441-cursor-decoding.patch'
    subprocess.run(['git', 'apply', '--check', str(patch)], cwd=source, check=True)
    subprocess.run(['git', 'apply', str(patch)], cwd=source, check=True)

if __name__ == '__main__': main()
