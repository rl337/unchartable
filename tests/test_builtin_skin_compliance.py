"""The CI validator must reject regressions, not merely list existing packs."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('skin_compliance',ROOT/'scripts/check_builtin_skins.py')
validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)

class BuiltinComplianceTests(unittest.TestCase):
    def test_controls_reject_stretched_and_invisible_artwork(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'neostudio-macos'
            shutil.copytree(ROOT/'src/unchartable/data/skins/neostudio-macos',root)
            path=root/'skin-defs.svg';tree=ET.parse(path)
            close=next(e for e in tree.getroot().iter() if e.get('id')=='chrome-title_close')
            close.set('viewBox','0 0 120 32')
            for child in close:child.set('opacity','0')
            tree.write(path,encoding='unicode')
            report=validator.check_pack(root,'desktop-instruments-v1')
            self.assertTrue(any(e['check']=='control geometry/title_close' for e in report['errors']))
            self.assertTrue(any(e['check']=='control/title_close/normal' for e in report['errors']))

    def test_inventory_cannot_hide_missing_packs_or_downgrade_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'skins.json').write_text(json.dumps({'skins':[]}))
            result=validator.validate(root,{'required':'desktop-instruments-v1'},root/'report')
            self.assertFalse(result['passed']);self.assertTrue(result['errors']);self.assertTrue(result['skins'][0]['errors'])
            pack=root/'neostudio-macos';shutil.copytree(ROOT/'src/unchartable/data/skins/neostudio-macos',pack)
            report=validator.check_pack(pack,'chrome-basic')
            self.assertEqual(report['errors'][0]['check'],'schema/profile')
            downgraded=validator.validate(root,{'neostudio-macos':'chrome-basic'},root/'report')
            self.assertTrue(any('requires full' in error for error in downgraded['errors']))

    def test_fresh_baker_produces_compliant_controls_and_contrast_is_checked(self):
        from unchartable import bake_desktop_skin_pack,SkinPackConfig
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'sample'
            bake_desktop_skin_pack(SkinPackConfig('sample','#ffffff','#111111','#336699'),root)
            self.assertFalse(validator.check_pack(root,'desktop-instruments-v1')['errors'])
            path=root/'skin-defs.svg';tree=ET.parse(path)
            close=next(e for e in tree.getroot().iter() if e.get('id')=='chrome-title_close')
            for node in close.iter():
                for attr in ('fill','stroke'):
                    if node.get(attr) not in (None,'none'):node.set(attr,'#ffffff')
            tree.write(path,encoding='unicode')
            report=validator.check_pack(root,'desktop-instruments-v1')
            self.assertTrue(any(e['check']=='control/title_close/normal' and 'contrast' in e['message'] for e in report['errors']))
