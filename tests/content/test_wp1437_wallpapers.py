import importlib.util
from pathlib import Path
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('wallpapers', ROOT / 'tools/stage_ui_wallpapers_wp1437.py')
wallpapers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wallpapers)


class WallpaperTests(unittest.TestCase):
    def test_original_artwork_replaces_black_override_without_touching_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data/Splash').mkdir(parents=True)
            source = root / 'data/Splash/Test.tga'
            image = Image.new('RGB', (512, 512), (255, 0, 0))
            image.paste((0, 255, 0), (256, 0, 512, 512))
            image.save(source)
            before = source.read_bytes()
            result = wallpapers.stage_wallpapers(root / 'data', root / 'stage')
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(result['rgba_bytes_each'], 262144)
            with Image.open(root / 'stage/USRDIR/ps3-lowmem/Splash/Test.tga') as output:
                self.assertEqual(output.size, (256, 256))
                self.assertEqual(output.getpixel((0, 0)), (255, 0, 0))
                self.assertEqual(output.getpixel((255, 0)), (0, 255, 0))

    def test_rejects_black_one_pixel_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data/Splash').mkdir(parents=True)
            Image.new('RGB', (1, 1)).save(root / 'data/Splash/Test.tga')
            with self.assertRaises(ValueError):
                wallpapers.stage_wallpapers(root / 'data', root / 'stage')


if __name__ == '__main__':
    unittest.main()
