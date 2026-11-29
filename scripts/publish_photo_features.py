#!/usr/bin/env python3
"""Publish 20 original, archival photo-led wrestling features with verified Commons licenses.

Does not fetch or copy copyrighted WWE/AEW photos; only uses Commons FilePath
remote thumbnails of individually checked CC0, CC-BY or CC-BY-SA files.
Content is source-linked original editorial work, not breaking-news automation.
Safe to rerun: deterministic output and marker-based insertion.
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://wrestlewire-site.yuvraajsingh1155.workers.dev"
TODAY = "2026-11-29"
DATA = ("photo-features-wwe-2026-11-29.json", "photo-features-aew-2026-11-29.json")
LICENSES = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 2.0": "https://creativecommons.org/licenses/by-sa/2.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
}
START = "<!-- WRESTLEWIRE_20_PHOTO_STORIES_START -->"
END = "<!-- WRESTLEWIRE_20_PHOTO_STORIES_END -->"
CSS = '<link rel="stylesheet" href="/assets/ww-photo-stories.css">'
ICON = '<link rel="icon" href="/favicon.svg" type="image/svg+xml">'


def e(v: str) -> str:
    return html.escape(str(v), quote=True)


def photo_urls(filename: str) -> tuple[str, str]:
    assert re.fullmatch(r"[A-Za-z0-9 ,().&'!_-]+\.(?:jpg|jpeg|png)", filename, re.I), filename
    stem = quote(filename.replace(" ", "_"), safe="(),'!_-")
    return (
        "https://commons.wikimedia.org/wiki/Special:FilePath/" + stem + "?width=1200",
        "https://commons.wikimedia.org/wiki/File:" + stem,
    )


def load() -> list[dict]:
    items = []
    for name in DATA:
        rows = json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
        assert isinstance(rows, list), name
        items.extend(rows)
    assert len(items) == 20, f"Expected 20 checked articles, got {len(items)}"
    slugs, filenames = set(), set()
    for row in items:
        assert row["category"] in {"WWE", "AEW"}
        assert re.fullmatch(r"[a-z][a-z0-9-]{10,110}", row["slug"]), row["slug"]
        assert row["slug"] not in slugs, row["slug"]
        assert row["photo"] not in filenames, row["photo"]
        assert row["license"] in LICENSES, row["license"]
        assert len(row.get("sections", [])) >= 4
        assert all(len(p) >= 180 for heading, p in row["sections"])
        assert len(row["description"]) >= 75
        assert row["author"] and row["photoContext"] and row["subject"]
        assert row["source"].startswith("https://www.wwe.com/") if row["category"] == "WWE" else row["source"].startswith("https://www.allelitewrestling.com/")
        photo_urls(row["photo"])
        slugs.add(row["slug"])
        filenames.add(row["photo"])
    assert sum(x["category"] == "WWE" for x in items) == 9
    assert sum(x["category"] == "AEW" for x in items) == 11
    return items


def card(row: dict, *, caption: bool = False) -> str:
    thumb, _ = photo_urls(row["photo"])
    label = f'{row["category"]} · {row["tag"]}'
    return (
        f'<a class="ww-photo-story-card" href="/articles/{e(row["slug"])}/">'
        '<figure>'
        f'<img loading="lazy" decoding="async" width="1200" height="750" src="{e(thumb)}" alt="{e(row["subject"])} in a licensed archival wrestling photograph">'
        f'<span class="ww-photo-tag">{e(row["category"])}</span>'
        '</figure><div class="ww-photo-story-body">'
        f'<span style="color:#ff93a8;font-size:10px;font-weight:900">{e(label)}</span>'
        f'<h3>{e(row["title"])}</h3><p>{e(row["description"])}</p>'
        f'<span class="ww-photo-bottom">READ ORIGINAL FEATURE ↗</span>'
        '</div></a>'
    )


def image_credit(row: dict) -> str:
    lic = row["license"]
    return f'{row["author"]} · {lic}'


def article(row: dict, prev: dict, nxt: dict) -> str:
    thumb, file_page = photo_urls(row["photo"])
    license_url = LICENSES[row["license"]]
    slug = row["slug"]
    url = f"{BASE}/articles/{slug}/"
    title, desc = row["title"], row["description"]
    sections = "\n".join(f'<section><h2>{e(heading)}</h2><p>{e(para)}</p></section>' for heading, para in row["sections"])
    jsonld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "mainEntityOfPage": url,
        "headline": title,
        "description": desc,
        "image": [thumb],
        "datePublished": TODAY,
        "dateModified": TODAY,
        "author": {"@type": "Organization", "name": "WrestleWire Editorial"},
        "publisher": {"@type": "Organization", "name": "WrestleWire", "url": BASE},
        "isAccessibleForFree": True,
        "articleSection": row["category"] + " History & Analysis",
        "citation": row["source"],
    }
    schema = json.dumps(jsonld, ensure_ascii=False).replace("<", "\\u003c")
    nav = (
        '<header><div class="archive-wrap"><a class="archive-brand" href="/">WRESTLE<b>WIRE</b></a>'
        '<nav aria-label="Site links"><a href="/">Home</a><a href="/photo-stories/">New photo stories</a>'
        f'<a href="/{row["category"].lower()}/">{e(row["category"])}</a>'
        '<a href="/wrestlers/">Wrestlers</a></nav></div></header>'
    )
    fig = (
        '<figure class="hero-photo">'
        f'<img class="ww-licensed-photo" loading="eager" decoding="async" fetchpriority="high" width="1200" height="750" src="{e(thumb)}" alt="{e(row["photoContext"])}">'
        f'<figcaption><strong>Archive photo:</strong> {e(row["photoContext"])} '
        f'<strong>Photo:</strong> {e(row["author"])} — '
        f'<a href="{e(license_url)}" target="_blank" rel="noopener noreferrer">{e(row["license"])}</a>. '
        '<span>Image is displayed with CSS cropping on some screens.</span> '
        f'<a href="{e(file_page)}" target="_blank" rel="noopener noreferrer">Original image file / rights ↗</a>. '
        'Not an official WWE or AEW press photograph.</figcaption></figure>'
    )
    body = (
        '<div id="ww-reading-progress" role="presentation"></div>'
        '<div class="ww-article-tools" role="toolbar" aria-label="Reading actions">'
        '<a href="/photo-stories/">← All 20 stories</a>'
        f'<a href="/{row["category"].lower()}/">{e(row["category"])} hub</a>'
        '<button type="button" data-ww-reader-save aria-pressed="false">☆ Save</button>'
        '<button type="button" data-ww-reader-share>Share</button>'
        '<button type="button" data-ww-reader-theme>Theme</button>'
        '</div>'
        '<main class="story-content">'
        f'<div class="story-category">{e(row["category"])} · {e(row["tag"])} · ARCHIVAL EDITORIAL FEATURE</div>'
        f'<h1>{e(title)}</h1><p class="story-lead">{e(desc)}</p>'
        f'<div class="story-byline">By WrestleWire Editorial · Published <time datetime="{TODAY}">29 November 2026</time>'
        ' · Historical analysis, not a live news report · Approx. 3–4 min read</div>'
        + fig + sections
        + '<aside class="source-panel" aria-label="Primary historical source"><h2>Source &amp; verification</h2>'
        f'<p>Primary event or profile record: <a href="{e(row["source"])}" target="_blank" rel="noopener noreferrer nofollow">{e(row["category"])} official publication ↗</a>. '
        'WrestleWire’s original commentary is separate from the official source. '
        'The original photographer and image reuse license are linked immediately below the photograph.</p></aside>'
        '<p class="story-disclaimer"><strong>Editorial note:</strong> This newly published article covers documented historical events and career analysis. '
        'An older photograph is not presented as evidence of a different match or as a new announcement. '
        'Private salaries, medical diagnoses and contractual details are not guessed. WrestleWire is not affiliated with WWE or AEW.</p>'
        '<h2>Read more original photo stories</h2><div class="story-related">'
        f'<a href="/articles/{e(prev["slug"])}/">{e(prev["title"])} ↗</a>'
        f'<a href="/articles/{e(nxt["slug"])}/">{e(nxt["title"])} ↗</a>'
        '</div><p><a href="/photo-stories/">Browse all twenty features →</a></p></main>'
    )
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#090a0c">
<meta name="description" content="{e(desc)}">
<title>{e(title)} | WrestleWire</title>
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(thumb)}">
<meta property="og:image:alt" content="{e(row["photoContext"])}">
<meta property="article:published_time" content="{TODAY}T08:00:00+05:30">
{CSS}<link rel="stylesheet" href="/assets/ww-reader.css">{ICON}
<script>try{{let t=localStorage.getItem('ww.theme')||'dark';document.documentElement.dataset.wwTheme=t==='system'?(matchMedia('(prefers-color-scheme:light)').matches?'light':'dark'):t}}catch{{}}</script>
<script type="application/ld+json">{schema}</script>
</head><body class="ww-photo-reading">{nav}{body}
<footer>WRESTLEWIRE · Independent editorial · <a href="/media-credits/">Image rights</a> · <a href="/editorial-policy/">Editorial policy</a> · <a href="/contact/">Corrections</a></footer>
<script defer src="/assets/ww-reader.js"></script>
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token":"07d17fc48e50449187f9739232103de4"}}'></script></body></html>
'''


def hub(items: list[dict]) -> str:
    cards = "\n".join(card(row) for row in items)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>20 New Wrestling Photo Stories | WWE &amp; AEW | WrestleWire</title>
<meta name="description" content="Twenty newly published WWE and AEW historical features, each with a distinct commercial-reuse licensed wrestler photograph and source-linked original editorial analysis.">
<link rel="canonical" href="{BASE}/photo-stories/">{CSS}{ICON}</head>
<body class="ww-photo-archive"><header><div class="archive-wrap"><a class="archive-brand" href="/">WRESTLE<b>WIRE</b></a>
<nav><a href="/">Home</a><a href="/wwe/">WWE</a><a href="/aew/">AEW</a><a href="/wrestlers/">Wrestlers</a><a href="/media-credits/">Photo credits</a></nav></div></header>
<main class="archive-wrap"><div class="archive-lead"><div class="eyebrow">29 November 2026 · Newly published evergreen journalism</div>
<h1>20 REAL-PHOTO <span style="color:#e31837">WRESTLING STORIES.</span></h1>
<p>9 WWE + 11 AEW archival stories. Every article has a different real wrestling photograph with a checked Wikimedia Commons CC0, CC BY or CC BY-SA license. Historical photos are clearly dated and properly credited. These features are original commentary, not today's breaking news.</p></div>
<div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin:15px 0 24px">
<label for="searchPhotoStories" style="font-size:12px;font-weight:900">Find a story</label>
<input id="searchPhotoStories" type="search" placeholder="Wrestler, event, championship..." style="background:#202127;color:#fff;border:1px solid #583943;padding:11px;border-radius:9px;flex:1;min-width:180px;max-width:360px">
<button data-photo-filter="ALL" aria-pressed="true" style="background:#e31837;color:#fff;border:0;padding:10px 13px;border-radius:7px">All</button>
<button data-photo-filter="WWE" aria-pressed="false" style="background:#2c1b23;color:#fff;border:0;padding:10px 13px;border-radius:7px">WWE</button>
<button data-photo-filter="AEW" aria-pressed="false" style="background:#2c1b23;color:#fff;border:0;padding:10px 13px;border-radius:7px">AEW</button>
<span id="photoCount" style="font-size:12px;color:#ffb0c1;font-weight:900" aria-live="polite"></span>
</div>
<div class="ww-photo-news-grid" id="photoGallery">{cards}</div>
<p id="photoEmpty" hidden style="padding:25px;border:1px dashed #744054">No matching story. Try a different name or category.</p>
<p style="font-size:13px;color:#c9b8be">Images sourced from verified Wikimedia Commons licenses, not simply copied from WWE/AEW or Google Images. <a href="/media-credits/" style="color:#ff9caa">Photo rights and corrections ↗</a></p></main>
<footer><div class="archive-wrap">WrestleWire · Source-first wrestling features · <a href="/editorial-policy/" style="color:#ff9caa">Editorial standards</a></div></footer>
<script>(function(){{const q=document.getElementById("searchPhotoStories"),all=[...document.querySelectorAll(".ww-photo-story-card")],btns=[...document.querySelectorAll("[data-photo-filter]")],count=document.getElementById("photoCount"),empty=document.getElementById("photoEmpty");let cat="ALL";function update(){{const needle=q.value.trim().toLowerCase();let shown=0;all.forEach(el=>{{const show=(cat==="ALL"||el.querySelector(".ww-photo-tag").textContent===cat)&&el.textContent.toLowerCase().includes(needle);el.hidden=!show;if(show)shown++}});count.textContent=shown+" / "+all.length+" stories";empty.hidden=shown!==0}}btns.forEach(b=>b.addEventListener("click",()=>{{cat=b.dataset.photoFilter;btns.forEach(x=>{{x.setAttribute("aria-pressed",String(x===b));x.style.background=x===b?"#e31837":"#2c1b23"}});update()}}));q.addEventListener("input",update);update()}})();</script>
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token":"07d17fc48e50449187f9739232103de4"}}'></script></body></html>'''


def insert_marked(existing: str, new_html: str, *, marker: str) -> str:
    a, b = f"<!-- {marker}_START -->", f"<!-- {marker}_END -->"
    block = a + new_html + b
    if a in existing and b in existing:
        return existing[:existing.index(a)] + block + existing[existing.index(b) + len(b):]
    if a in existing or b in existing:
        raise ValueError("Partial marker insertion: " + marker)
    return ""  # Caller must select a deliberate new insertion point.


def write_if_changed(path: pathlib.Path, content: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.write_text(content, encoding="utf-8")
    return True


def update_index(items: list[dict]) -> bool:
    p = ROOT / "index.html"
    current = p.read_text(encoding="utf-8")
    cards = "\n".join(card(row) for row in items[:8])
    section = f'''<section class="ww-photo-news" id="fresh-photo-stories">
<div class="ww-photo-news-head"><div><div class="eyebrow">NEWLY PUBLISHED · 29 NOV 2026</div>
<h2>REAL PEOPLE. <span>REAL WRESTLING PHOTOS.</span></h2>
<p class="ww-photo-subtitle">Twenty new WWE and AEW historical explainers with 20 different reusable, creator-credited photos. Genuine archive images; no invented breaking headlines.</p></div>
<a class="ww-photo-cta" href="/photo-stories/">SEE ALL 20 PHOTO FEATURES ↗</a></div>
<div class="ww-photo-news-grid">{cards}</div>
</section>'''
    marker = "WRESTLEWIRE_20_PHOTO_STORIES"
    replaced = insert_marked(current, section, marker=marker)
    if replaced:
        current = replaced
    else:
        position = '<section id="latest" class="section-anchor">'
        if position not in current:
            raise ValueError("Homepage Latest anchor absent")
        current = current.replace(position, f'<!-- {marker}_START -->{section}<!-- {marker}_END -->\n' + position, 1)
    if CSS not in current:
        current = current.replace("</head>", CSS + "</head>", 1)
    return write_if_changed(p, current)


def update_hub(category: str, items: list[dict]) -> bool:
    p = ROOT / category.lower() / "index.html"
    source = p.read_text(encoding="utf-8")
    cards = "\n".join(card(x) for x in items[:5])
    section = (f'<section class="ww-photo-news" aria-label="New {category} photo features">'
               f'<div class="ww-photo-news-head"><div><div class="eyebrow">Freshly published archival features</div>'
               f'<h2>NEW {category} <span>PHOTO STORIES.</span></h2></div>'
               f'<a class="ww-photo-cta" href="/photo-stories/">VIEW ALL 20 ↗</a></div>'
               f'<div class="ww-photo-news-grid">{cards}</div></section>')
    marker = f"WW_NEW_{category}_PHOTO_FEATURES"
    replaced = insert_marked(source, section, marker=marker)
    if replaced:
        source = replaced
    else:
        first_section = source.index("</section>", source.index("<main")) + len("</section>")
        source = source[:first_section] + f'<!-- {marker}_START -->{section}<!-- {marker}_END -->' + source[first_section:]
    if CSS not in source:
        source = source.replace("</head>", CSS + "</head>", 1)
    return write_if_changed(p, source)


def update_rights(items: list[dict]) -> bool:
    p = ROOT / "data/photo-rights.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    known = {x["id"]: x for x in data["photos"]}
    for row in items:
        src, file_page = photo_urls(row["photo"])
        photo_id = "wrestlewire-2026-11-29-" + row["slug"]
        known[photo_id] = {
            "id": photo_id, "file": row["photo"], "url": src,
            "file_page": file_page, "author": row["author"],
            "license": row["license"], "license_url": LICENSES[row["license"]],
            "commercial_reuse": True, "modification_permitted": True,
            "attribution_required": row["license"] != "CC0 1.0",
            "credit": image_credit(row), "date": row["date"],
            "subjects": [row["subject"]], "event": row["photoContext"],
            "width": None, "height": None, "local_asset_path": None,
            "cropped": True, "verified": True, "license_verified_on": TODAY,
            "article_slug": row["slug"],
            "source": "Wikimedia Commons; original license and author individually checked on 2026-11-29",
        }
    data["photos"] = list(known.values())
    data["last_verified_utc"] = TODAY
    assert len([x for x in data["photos"] if str(x["id"]).startswith("wrestlewire-2026-11-29-")]) == 20
    return write_if_changed(p, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def update_credits(items: list[dict]) -> bool:
    p = ROOT / "media-credits/index.html"
    source = p.read_text(encoding="utf-8")
    entries = []
    for row in items:
        thumb, page = photo_urls(row["photo"])
        entries.append(
            '<article class="ww-tile">'
            f'<div class="ww-photo"><img loading="lazy" src="{e(thumb)}" alt="{e(row["subject"])} — {e(row["date"])}"></div>'
            f'<div class="ww-content"><span class="ww-label">{e(row["license"])}</span>'
            f'<h2>{e(row["subject"])}</h2><p>Photographer: {e(row["author"])}. {e(row["photoContext"])}</p>'
            f'<p><a href="{e(page)}" target="_blank" rel="noopener noreferrer" style="color:var(--ww-red);text-decoration:underline">Original image ↗</a>'
            f' · <a href="{e(LICENSES[row["license"]])}" target="_blank" rel="noopener noreferrer" style="color:var(--ww-red);text-decoration:underline">License ↗</a></p></div></article>'
        )
    block = "".join(entries)
    replaced = insert_marked(source, block, marker="WW_NEW_PHOTO_CREDITS")
    if replaced:
        source = replaced
    else:
        anchor = '</div><div class="ww-note" style="margin-top:24px">'
        if anchor not in source:
            raise ValueError("Photo rights grid end not found")
        source = source.replace(anchor, '<!-- WW_NEW_PHOTO_CREDITS_START -->' + block +
                                '<!-- WW_NEW_PHOTO_CREDITS_END -->' + anchor, 1)
    return write_if_changed(p, source)


def update_sitemap(items: list[dict]) -> bool:
    p = ROOT / "sitemap.xml"
    content = p.read_text(encoding="utf-8")
    new = [BASE + "/photo-stories/"] + [BASE + "/articles/" + row["slug"] + "/" for row in items]
    for link in new:
        el = "<loc>" + e(link) + "</loc>"
        if el not in content:
            content = content.replace("</urlset>", "  <url>" + el + "</url>\n</urlset>")
    root = ET.fromstring(content)
    urls = [x.text for x in root.findall(".//{*}loc")]
    assert len(urls) == len(set(urls)), "Sitemap contains duplicate URLs"
    assert all(link in urls for link in new)
    return write_if_changed(p, content)


def main() -> None:
    items = load()
    changes = []
    for i, row in enumerate(items):
        dest = ROOT / "articles" / row["slug"] / "index.html"
        if dest.exists() and not dest.read_text(encoding="utf-8").count("ww-photo-reading"):
            raise ValueError("Refusing overwrite of an unrelated existing article: " + row["slug"])
        if write_if_changed(dest, article(row, items[(i - 1) % len(items)], items[(i + 1) % len(items)])):
            changes.append(dest.relative_to(ROOT).as_posix())
    if write_if_changed(ROOT / "photo-stories/index.html", hub(items)):
        changes.append("photo-stories/index.html")
    if update_index(items):
        changes.append("index.html")
    for cat in ("WWE", "AEW"):
        if update_hub(cat, [r for r in items if r["category"] == cat]):
            changes.append(cat.lower() + "/index.html")
    if update_rights(items):
        changes.append("data/photo-rights.json")
    if update_credits(items):
        changes.append("media-credits/index.html")
    if update_sitemap(items):
        changes.append("sitemap.xml")
    print("Published", len(items), "new unique-photo features (WWE: 9, AEW: 11).")
    print("Updated", len(changes), "files:", ", ".join(changes))
    print("No paid APIs, AI image generation, or unauthorized WWE/AEW photo copying used.")


if __name__ == "__main__":
    main()
