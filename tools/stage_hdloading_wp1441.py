"""Stage privately extracted HDLoading artwork at the PS3 loading texture budget.

Run with Pillow: python tools/stage_hdloading_wp1441.py <extracted Data Files> <new output>
The original archive/artwork and previous hardware packages are never modified.
"""
import argparse
import json
from pathlib import Path
import stage_ui_wallpapers_wp1437 as staging

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data_root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    expected = {'Bonelord', 'ClannDaddy', 'Clannfear', 'Daedroth', 'Hunger', 'KwamaWarrior',
        'Netch', 'NixHound', 'Siltstriker', 'Skeleton', 'SphereCenturion'}
    assert {p.stem for p in (args.data_root / 'Splash').glob('*.tga')} == {
        'Splash_' + name for name in expected}
    staging.SIZE = 512
    print(json.dumps(staging.stage_wallpapers(args.data_root, args.output), indent=2))

if __name__ == '__main__': main()
