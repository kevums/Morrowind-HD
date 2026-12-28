from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]


class MenuResourceTests(unittest.TestCase):
    def test_menu_has_transparent_text_states_for_focus_press_and_disabled(self):
        resource = ET.parse(ROOT / 'config/ui-wp1438/openmw_ps3_menu.skin.xml').getroot().find('Resource')
        self.assertEqual(resource.get('name'), 'MW_PS3_MainMenuButton')
        basis = resource.find('BasisSkin')
        self.assertEqual(basis.get('type'), 'SimpleText')
        states = {s.get('name'): s.get('colour') for s in basis.findall('State')}
        self.assertNotEqual(states['normal'], states['highlighted'])
        self.assertNotEqual(states['normal'], states['disabled'])
        self.assertIn('pushed', states)
        self.assertEqual(resource.findall('Child'), [])

    def test_mod_config_wont_request_text_input_or_start_unfinished_multiplayer(self):
        layout = ET.parse(ROOT / 'config/ui-wp1438/openmw_ps3_mod_config.layout').getroot()
        widgets = {w.get('name'): w for w in layout.iter('Widget') if w.get('name')}
        props = lambda name: {p.get('key'): p.get('value') for p in widgets[name].findall('Property')}
        self.assertEqual(props('Status')['ReadOnly'], 'true')
        self.assertEqual(props('Status')['NeedKey'], 'false')
        self.assertEqual(props('Start')['Enabled'], 'false')
        self.assertIn('incomplete', props('Status')['Caption'])
        self.assertEqual(widgets['Mods'].get('type'), 'ListBox')
        self.assertEqual(widgets['Page'].get('type'), 'ScrollView')
        self.assertEqual(widgets['_Main'].get('layer'), 'Modal')


if __name__ == '__main__':
    unittest.main()
