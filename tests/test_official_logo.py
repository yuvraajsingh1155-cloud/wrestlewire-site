"""Prove the chosen brand logo appears everywhere without disrupting editorial data."""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import apply_official_logo as brand
import build_official_logo as asset


class ChosenLogoUnitTests(unittest.TestCase):
    def test_approved_user_image_is_extractable(self):
        image, source, b64 = asset.approved_source()
        self.assertGreater(image.width, 500)
        self.assertGreater(len(source), 15_000)
        self.assertGreater(len(b64), 20_000)
        self.assertEqual(image.mode, "RGBA")

    def test_new_assets_are_the_exact_approved_brand(self):
        paths = asset.create()
        self.assertTrue((ROOT / "favicon.ico").exists())
        self.assertTrue((ROOT / "favicon.svg").exists())
        self.assertTrue((ROOT / "assets/wrestlewire-logo.webp").exists())
        self.assertTrue((ROOT / "assets/wrestlewire-social.jpg").exists())
        self.assertTrue((ROOT / "assets/wrestlewire-icon-512.png").exists())
        self.assertEqual(len(paths), 8)

    def test_original_main_logo_is_replaced(self):
        document = ('<!doctype html><html><head><title>WrestleWire</title>'
                    '<link rel="icon" href="/favicon.svg"></head><body>'
                    '<nav><a href="#" class="logo" aria-label="WrestleWire homepage">'
                    '<svg><use href="#maskIcon"></use></svg><span>WRESTLE<b>WIRE</b></span>'
                    '</a></nav><main>Important news</main><footer>Copyright</footer></body></html>')
        page = brand.transform_html(document, ROOT / "index.html")
        self.assertIn('class="ww-home-official-image"', page)
        self.assertNotIn('<use href="#maskIcon">', page)
        self.assertIn('href="/favicon.ico?v=', page)
        self.assertIn("wrestlewire-social.jpg", page)
        self.assertIn("Important news", page)

    def test_article_brand_bar_and_logo_are_once_only(self):
        path = ROOT / "articles" / "some-article" / "index.html"
        original = ('<!doctype html><html><head><title>My wrestling article</title>'
                    '<link rel="canonical" href="https://example.com/article">'
                    '</head><body><header>Old header</header>'
                    '<main><p>Source-linked original article.</p></main>'
                    '<footer>Keep this footer.</footer></body></html>')
        once = brand.transform_html(original, path)
        twice = brand.transform_html(once, path)
        self.assertEqual(once, twice)
        self.assertEqual(once.count('class="ww-brand-bar"'), 1)
        self.assertEqual(once.count('class="ww-official-footer-logo"'), 1)
        self.assertIn("Source-linked original article.", once)
        self.assertIn('<link rel="canonical" href="https://example.com/article">', once)

    def test_preserve_hero_photos_and_augment_publisher_schema(self):
        old = {"@context": "https://schema.org", "@type": "Article",
               "headline": "A real wrestling event",
               "image": ["https://commons.wikimedia.org/photo.jpg"],
               "publisher": {"@type": "Organization", "name": "WrestleWire"}}
        doc = ('<html><head><meta property="og:image" '
               'content="https://commons.wikimedia.org/photo.jpg">'
               '<script type="application/ld+json">' + json.dumps(old) + '</script>'
               '</head><body><main>Historical article</main></body></html>')
        updated = brand.transform_html(doc, ROOT / "articles" / "historic" / "index.html")
        self.assertIn('content="https://commons.wikimedia.org/photo.jpg"', updated)
        self.assertIn('"logo":', updated)
        self.assertIn("wrestlewire-icon-512.png", updated)
        self.assertIn("Historical article", updated)

    def test_current_production_pages_are_branded(self):
        html_paths = [ROOT / "index.html", *ROOT.glob("**/index.html")]
        self.assertGreaterEqual(len(html_paths), 450)
        for path in html_paths:
            contents = path.read_text(encoding="utf-8")
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn(brand.BRAND_HEAD_START, contents)
                self.assertIn('href="/favicon.ico?v=', contents)
                self.assertIn("/assets/wrestlewire-brand.css", contents)
                if path in (ROOT / "index.html", ROOT / "hi" / "index.html"):
                    self.assertIn('class="ww-home-official-image"', contents)
                else:
                    self.assertIn('class="ww-brand-bar"', contents)
                if "<footer" in contents:
                    self.assertIn('class="ww-official-footer-logo"', contents)
        manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["icons"]), 2)
        self.assertIn("wrestlewire-icon-512.png", manifest["icons"][1]["src"])


if __name__ == "__main__":
    unittest.main()
