#!/usr/bin/env python3
"""Offline publication integrity checks. No external requests or paid services."""
from pathlib import Path
from urllib.parse import urlparse, unquote
import json, re, sys, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://wrestlewire-site.yuvraajsingh1155.workers.dev"
errors = []
def fail(msg): errors.append(msg)
def slug(name):
    import unicodedata
    name = unicodedata.normalize("NFKD", name.lower())
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", name))
def check_page(rel, kind):
    path = ROOT / rel
    if not path.is_file(): fail(f"Missing {kind}: {rel}"); return
    content = path.read_text(encoding="utf-8")
    if not re.search(r"<title>[^<]+</title>", content, re.I): fail(f"No title: {rel}")
    if not re.search(r'<meta name="description" content="[^"]+', content, re.I): fail(f"No description: {rel}")
    if not re.search(r'<link rel="canonical" href="https?://[^"]+', content, re.I): fail(f"No canonical: {rel}")
    expected = BASE + "/" + str(rel).removesuffix("/index.html").removesuffix("index.html").strip("/") + "/"
    match = re.search(r'<link rel="canonical" href="([^"]+)"', content, re.I)
    if match and match.group(1) != expected: fail(f"Wrong canonical: {rel}: {match.group(1)}")
    for link in re.findall(r'(?:src|href)="/([^"#?]+)', content):
        if link.startswith(("api/", "cdn-cgi/")): continue
        target = ROOT / unquote(link)
        if not target.exists() and not (target / "index.html").exists(): fail(f"Broken local link: {rel} -> /{link}")

original = json.loads((ROOT / "data/wrestler-editorial-profiles.json").read_text(encoding="utf-8"))
expanded = json.loads((ROOT / "data/wrestlers-expanded.json").read_text(encoding="utf-8"))
roster = original + expanded
names = [w["n"].casefold() for w in roster]
if len(names) != len(set(names)): fail("Duplicate wrestler names")
if len(roster) != 349: fail(f"Expected 349 wrestler entries, found {len(roster)}")
for w in roster: check_page(Path("wrestlers") / slug(w["n"]) / "index.html", "wrestler profile")
features = json.loads((ROOT / "data/features-100.json").read_text(encoding="utf-8"))
if len(features) != 100: fail(f"Expected 100 feature records, found {len(features)}")
for f in features:
    key = f["slug"]
    rel = Path("articles") / key / "index.html"
    check_page(rel, "feature article")
    cover = ROOT / "assets/features" / (key + ".svg")
    if not cover.is_file(): fail(f"Missing feature cover: {key}")
    elif not any(term in (ROOT / rel).read_text(encoding="utf-8") for term in ("/assets/features/" + key + ".svg", "ww-branded-cover", "ww-license-figure")): fail(f"Missing article image or original nameplate: {key}")
    if 'const q="' in (ROOT / rel).read_text(encoding="utf-8"): fail(f"Legacy Commons image override remains: {key}")
article_dirs = sorted((ROOT / "articles").glob("*/index.html"))
for p in article_dirs: check_page(p.relative_to(ROOT), "article")
photo_data_files = [ROOT / "data/photo-features-wwe-2026-11-29.json", ROOT / "data/photo-features-aew-2026-11-29.json"]
photo_features = {}
for datafile in photo_data_files:
    if datafile.is_file():
        for item in json.loads(datafile.read_text(encoding="utf-8")):
            if item["slug"] in photo_features: fail(f"Duplicate new photo feature: {item['slug']}")
            photo_features[item["slug"]] = item
rights = json.loads((ROOT / "data/photo-rights.json").read_text(encoding="utf-8"))
rights_by_slug = {p.get("article_slug"): p for p in rights["photos"] if p.get("article_slug")}
for p in article_dirs:
    key = p.parent.name
    html = p.read_text(encoding="utf-8")
    if key in photo_features:
        license_entry = rights_by_slug.get(key)
        if not license_entry: fail(f"No verified photo rights record: {key}")
        else:
            if not license_entry.get("verified") or not license_entry.get("commercial_reuse"): fail(f"Photo rights insufficient: {key}")
            if license_entry["url"] not in html: fail(f"Photo missing from page: {key}")
            if license_entry["file_page"] not in html: fail(f"Original photo link missing: {key}")
            if license_entry["license_url"] not in html: fail(f"License link missing: {key}")
            if license_entry["author"] not in html: fail(f"Photographer credit missing: {key}")
        if 'class="ww-licensed-photo"' not in html: fail(f"No real photo element: {key}")
    else:
        if not (ROOT / "assets/features" / (key + ".svg")).exists(): fail(f"Missing cover for article: {key}")
        elif not any(term in html for term in ("/assets/features/" + key + ".svg", "ww-branded-cover", "ww-license-figure")): fail(f"Article has no original cover or verified photo: {key}")
tree = ET.parse(ROOT / "sitemap.xml")
urls = [x.text for x in tree.findall(".//{*}loc")]
if len(urls) != len(set(urls)): fail("Duplicate sitemap URLs")
for p in article_dirs + list((ROOT / "wrestlers").glob("*/index.html")):
    if p.parent.name == "profile": continue
    link = BASE + "/" + p.relative_to(ROOT).as_posix().removesuffix("index.html")
    if link not in urls: fail(f"Missing sitemap URL: {link}")
for url in urls:
    if not url.startswith(BASE + "/"): fail(f"Unexpected sitemap host: {url}"); continue
    rel = url.removeprefix(BASE + "/").strip("/")
    if not (ROOT / rel / "index.html").exists() and not (ROOT / rel).is_file() and not (rel == "" and (ROOT / "index.html").is_file()): fail(f"Dead sitemap target: {url}")
print(f"Checked {len(roster)} wrestlers, {len(article_dirs)} articles, {len(features)} feature covers, {len(urls)} sitemap URLs")
if errors:
    for err in errors[:100]: print("ERROR:", err)
    print(f"FAIL: {len(errors)} errors")
    sys.exit(1)
print("PASS: publication integrity checks")
