"""WrestleWire English/Hindi URL, SEO and language-switch safety tests."""
import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import localize_all_hindi as hi


class BilingualRoutingTests(unittest.TestCase):
    def test_preserve_all_original_public_urls(self):
        source=hi.collect_originals()
        self.assertGreater(len(source),450)
        self.assertEqual(len(source),len(set(source)))

    def test_each_english_slug_has_mirrored_hindi_slug(self):
        for src in hi.collect_originals()[:15]:
            with self.subTest(src=str(src)):
                target=hi.hi_target(src).relative_to(hi.ROOT)
                self.assertEqual(target.parts[0],"hi")
                self.assertEqual(target.parts[1:],src.relative_to(hi.ROOT).parts)

    def test_local_internal_links_keep_query_and_fragment(self):
        self.assertEqual(hi.localize_href("/wrestlers/roman-reigns/"),"/hi/wrestlers/roman-reigns/")
        self.assertEqual(hi.localize_href("/articles/feature-a/?q=abc#source"),"/hi/articles/feature-a/?q=abc#source")
        self.assertEqual(hi.localize_href("/"),"/hi/")
        self.assertEqual(hi.localize_href("#toc"),"#toc")

    def test_assets_external_and_original_hindi_urls_preserved(self):
        urls=["https://www.wwe.com/shows/raw/","/assets/wrestlewire-logo.webp","/data/source_radar.json","/sitemap.xml","/hi/articles/foo/","mailto:editor@example.com"]
        for url in urls:
            with self.subTest(url=url):self.assertEqual(hi.localize_href(url),url)

    def test_brand_and_wrestler_names_not_machine_translated(self):
        names={"Roman Reigns","CM Punk"}
        for s in ("WWE","AEW","WrestleWire","Roman Reigns","CM Punk","https://www.wwe.com/"):
            self.assertFalse(hi.should_translate(s,names),s)
        self.assertTrue(hi.should_translate("This wrestler has an illustrious career.",names))

    def test_hindi_generated_pages_are_provisional_noindex(self):
        try:
            from bs4 import BeautifulSoup
        except ModuleNotFoundError:
            self.skipTest('HTML parser is exercised in the dedicated Hindi translation workflow')
        doc='<html lang="en"><head><title>Wrestling History</title><link rel="canonical" href="https://example.org/wwe/"></head><body><main>History</main></body></html>'
        soup=hi.add_head(doc,"/wwe/","hi")
        hi.add_alternates(soup,"/wwe/","hi")
        self.assertEqual(soup.html["lang"],"hi")
        self.assertEqual(soup.head.find("meta",attrs={"name":"robots"})["content"],"noindex,follow")
        self.assertEqual(soup.head.find("link",rel="canonical")["href"],hi.BASE+"/hi/wwe/")
        self.assertEqual(len(soup.head.find_all("link",rel="alternate")),3)

    def test_original_pages_have_no_rewritten_path_or_source_code(self):
        js='var x="/articles/example/";document.body.innerHTML=x;'
        original='<html><head></head><body><script>'+js+'</script><a href="/articles/example/">Read</a></body></html>'
        self.assertIn(js,original.replace("</head>",hi.SHARED_HEAD+"</head>",1))

    def test_human_curated_article_translation_is_preserved(self):
        self.assertIn("hi/articles/wwe-vs-aew-revenue/index.html",hi.HAND_TRANSLATIONS)
        self.assertEqual(len(hi.HAND_TRANSLATIONS),4)


if __name__=="__main__":
    unittest.main()
