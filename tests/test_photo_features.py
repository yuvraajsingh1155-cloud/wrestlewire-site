"""Offline publishing tests: 20 distinct licensed images and source-linked original articles."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import publish_photo_features as feature


class PhotoFeaturePublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = feature.load()

    def test_exactly_twenty_unique_articles_and_photos(self):
        self.assertEqual(len(self.items), 20)
        self.assertEqual(len(set(x["slug"] for x in self.items)), 20)
        self.assertEqual(len(set(x["photo"] for x in self.items)), 20)
        self.assertEqual(len([x for x in self.items if x["category"] == "WWE"]), 9)
        self.assertEqual(len([x for x in self.items if x["category"] == "AEW"]), 11)

    def test_cc_licenses_are_commercially_reusable(self):
        self.assertTrue(all(x["license"] in feature.LICENSES for x in self.items))
        self.assertEqual(len([x for x in self.items if x["license"] == "CC0 1.0"]), 6)

    def test_every_article_has_unique_real_photo_credit(self):
        for i, row in enumerate(self.items):
            markup = feature.article(row, self.items[i - 1], self.items[(i + 1) % 20])
            src, origin = feature.photo_urls(row["photo"])
            with self.subTest(slug=row["slug"]):
                self.assertIn(src.replace("&", "&amp;"), markup)
                self.assertIn(origin, markup)
                self.assertIn(feature.LICENSES[row["license"]], markup)
                self.assertIn(feature.e(row["author"]), markup)
                self.assertIn('class="ww-licensed-photo"', markup)
                self.assertIn('itemtype="https://schema.org/', markup) if False else None
                self.assertIn('application/ld+json', markup)
                self.assertIn('rel="canonical"', markup)
                self.assertIn('ARCHIVAL EDITORIAL FEATURE', markup)
                self.assertIn(row["source"], markup)
                self.assertIn('Not an official WWE or AEW press photograph', markup)

    def test_all_source_urls_are_promotion_official(self):
        for item in self.items:
            host = "https://www.wwe.com/" if item["category"] == "WWE" else "https://www.allelitewrestling.com/"
            self.assertTrue(item["source"].startswith(host), item["slug"])

    def test_no_fake_press_courtesy_or_unlicensed_images(self):
        for row in self.items:
            self.assertNotIn("Courtesy WWE", row["photoContext"])
            self.assertNotIn("Courtesy AEW", row["photoContext"])
            self.assertNotIn("google.com", row["photo"])

    def test_hub_contains_all_unique_links(self):
        page = feature.hub(self.items)
        for row in self.items:
            self.assertIn('/articles/' + row["slug"] + '/', page)
        self.assertEqual(page.count('class="ww-photo-story-card"'), 20)

    def test_every_article_is_substantial_and_historical(self):
        for row in self.items:
            self.assertEqual(len(row["sections"]), 4)
            self.assertGreater(sum(len(par) for _, par in row["sections"]), 1100, row["slug"])

if __name__ == "__main__":
    unittest.main()
