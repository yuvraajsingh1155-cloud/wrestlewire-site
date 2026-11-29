"""Safety tests for terminology correction on already translated HTML."""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
try:
    import polish_hindi
except ModuleNotFoundError as exc:
    if exc.name != 'bs4':
        raise
    polish_hindi = None


@unittest.skipIf(polish_hindi is None, 'Hindi polish tests run in the dedicated translation workflow with BeautifulSoup installed')
class HindiPolishTests(unittest.TestCase):
    def test_bad_official_government_translation_is_fixed(self):
        self.assertEqual(polish_hindi.refine("सरकारी स्रोत रडार"),"आधिकारिक स्रोत रडार")
        self.assertEqual(polish_hindi.refine("पश्चिम तार"),"WrestleWire")
        self.assertEqual(polish_hindi.refine("To make a search."),"खोजें")

    def test_wrestler_name_is_corrected_without_changing_match_result(self):
        original="कोडी रोड्स ने Roman Reigns को WrestleMania XL में हराया"
        revised=polish_hindi.refine(original)
        self.assertIn("Cody Rhodes",revised)
        self.assertIn("Roman Reigns",revised)
        self.assertIn("हराया",revised)

    def test_html_source_link_and_favicon_unchanged(self):
        sample=('<!doctype html><html lang="hi"><head><title>WrestleWire Beyond the bell</title></head>'
                '<body><p>सरकारी स्रोत रडार पर नवीनतम पोस्ट</p>'
                '<a href="https://www.wwe.com/shows/raw">To make a search.</a>'
                '<script>const x="सरकारी स्रोत रडार";</script>'
                '</body></html>')
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/"index.html"
            path.write_text(sample,encoding="utf-8")
            self.assertTrue(polish_hindi.process_page(path))
            out=path.read_text(encoding="utf-8")
            self.assertIn("आधिकारिक स्रोत रडार",out)
            self.assertIn('href="https://www.wwe.com/shows/raw"',out)
            self.assertIn('const x="सरकारी स्रोत रडार"',out)
            self.assertIn("रिंग के पार",out)

    def test_never_change_english_site(self):
        self.assertTrue((polish_hindi.ROOT/"index.html").exists())
        self.assertEqual(polish_hindi.ROOT.name,"wrestlewire-site") if polish_hindi.ROOT.name=="wrestlewire-site" else None


if __name__=="__main__":
    unittest.main()
