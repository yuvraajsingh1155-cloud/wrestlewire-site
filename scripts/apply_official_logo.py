#!/usr/bin/env python3
"""Apply the user's exact approved WrestleWire emblem across every HTML page.

Non-destructive: keeps article writing, photo credits, SEO titles, canonical
links, existing hero images and script content. Idempotent with stable markers.
Derived assets come from scripts/build_official_logo.py (same approved image).
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://wrestlewire-site.yuvraajsingh1155.workers.dev"
ASSET = "/assets/wrestlewire-logo.webp"
SOCIAL = BASE + "/assets/wrestlewire-social.jpg"
ICON = BASE + "/assets/wrestlewire-icon-512.png"
VERSION = "20261129"
BRAND_HEAD_START = "<!-- WW_OFFICIAL_LOGO_HEAD_START -->"
BRAND_HEAD_END = "<!-- WW_OFFICIAL_LOGO_HEAD_END -->"
BODY_START = "<!-- WW_OFFICIAL_LOGO_BODY_START -->"
BODY_END = "<!-- WW_OFFICIAL_LOGO_BODY_END -->"
FOOTER_START = "<!-- WW_OFFICIAL_LOGO_FOOTER_START -->"
FOOTER_END = "<!-- WW_OFFICIAL_LOGO_FOOTER_END -->"


def update_block(source: str, start: str, end: str, content: str) -> str | None:
    if start in source and end in source:
        a = source.index(start)
        b = source.index(end, a) + len(end)
        return source[:a] + start + content + end + source[b:]
    if start in source or end in source:
        raise ValueError("Incomplete brand markers")
    return None


def head_tags() -> str:
    return (
        "\n"
        '<link rel="icon" href="/favicon.ico?v=' + VERSION + '" sizes="any">\n'
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg?v=' + VERSION + '">\n'
        '<link rel="icon" type="image/png" sizes="48x48" href="/assets/wrestlewire-icon-48.png?v=' + VERSION + '">\n'
        '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v=' + VERSION + '">\n'
        '<link rel="manifest" href="/manifest.webmanifest">\n'
        '<link rel="stylesheet" href="/assets/wrestlewire-brand.css?v=' + VERSION + '">\n'
        '<meta name="application-name" content="WrestleWire">\n'
        '<meta property="og:site_name" content="WrestleWire">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        '<link rel="preload" href="' + ASSET + '" as="image" type="image/webp">\n'
    )


def organization_ld() -> str:
    object_ = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": BASE + "/#organization",
        "name": "WrestleWire",
        "url": BASE + "/",
        "logo": {"@type": "ImageObject", "url": ICON, "width": 512, "height": 512},
        "image": SOCIAL,
    }
    return '<script type="application/ld+json">' + json.dumps(object_, separators=(",", ":")) + "</script>\n"


def brand_bar(hindi: bool = False) -> str:
    """Keep the exact chosen emblem, but route its toolbar within the chosen language."""
    prefix = "/hi" if hindi else ""
    home = prefix + "/"
    tag = "रिंग के पार" if hindi else "BEYOND THE BELL"
    nav_label = "WrestleWire के पेज" if hindi else "WrestleWire quick links"
    links = (
        (home, "होम" if hindi else "Home"),
        (prefix + "/latest/", "ताज़ा अपडेट" if hindi else "Latest"),
        (prefix + "/wrestlers/", "रेसलर्स" if hindi else "Wrestlers"),
        (prefix + "/search/", "खोजें" if hindi else "Search"),
    )
    nav = "".join('<a href="' + url + '">' + label + '</a>' for url,label in links)
    return (
        '<div class="ww-brand-bar" aria-label="WrestleWire official brand">'
        '<a href="' + home + '" class="ww-brand-link" aria-label="WrestleWire homepage">'
        '<img class="ww-brand-image" src="' + ASSET + '" '
        'alt="WrestleWire championship-belt wrestling-ring logo" '
        'width="600" height="433" decoding="async"></a>'
        '<span class="ww-brand-tag">' + tag + '</span>'
        '<nav class="ww-brand-nav" aria-label="' + nav_label + '">'
        + nav + '</nav></div>\n'
    )


def footer_logo(hindi: bool = False) -> str:
    home = "/hi/" if hindi else "/"
    return (
        '<a class="ww-official-footer-logo" href="' + home + '" '
        'aria-label="WrestleWire — go to homepage">'
        '<img src="' + ASSET + '" width="600" height="433" loading="lazy" '
        'alt="WrestleWire official championship-belt logo"></a>'
    )


def add_sitewide_structured_data(document: str) -> str:
    """Add logo to Article.publisher without changing other article schema."""
    def apply(match: re.Match[str]) -> str:
        try:
            data = json.loads(match.group(2))
        except (json.JSONDecodeError, ValueError):
            return match.group(0)
        if not isinstance(data, dict):
            return match.group(0)
        types = data.get("@type", [])
        if isinstance(types, str):
            types = [types]
        if not any(kind in {"Article", "NewsArticle", "BlogPosting"} for kind in types):
            return match.group(0)
        publisher = data.get("publisher")
        if not isinstance(publisher, dict):
            publisher = {"@type": "Organization", "name": "WrestleWire"}
        publisher["logo"] = {
            "@type": "ImageObject",
            "url": ICON,
            "width": 512,
            "height": 512,
        }
        data["publisher"] = publisher
        content = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        return match.group(1) + content + match.group(3)
    return re.sub(
        r'(<script\b[^>]*\btype=["\']application/ld\+json["\'][^>]*>)([\s\S]*?)(</script>)',
        apply, document, flags=re.I
    )


def transform_html(html: str, path: pathlib.Path) -> str:
    if not re.search(r'<html\b', html, re.I):
        return html
    if not re.search(r'</head\s*>', html, re.I) or not re.search(r'<body\b', html, re.I):
        raise ValueError("Unusual HTML file missing head/body: " + str(path))

    # Old favicon and PWA declarations must not compete with the selected logo.
    html = re.sub(
        r'<link\b(?=[^>]*\brel=["\'](?:shortcut\s+)?icon["\'])[^>]*>',
        "", html, flags=re.I
    )
    html = re.sub(
        r'<link\b(?=[^>]*\brel=["\']apple-touch-icon["\'])[^>]*>',
        "", html, flags=re.I
    )
    html = re.sub(
        r'<link\b(?=[^>]*\brel=["\']manifest["\'])[^>]*>',
        "", html, flags=re.I
    )
    html = re.sub(
        r'<meta\b(?=[^>]*\bname=["\']application-name["\'])[^>]*>', "", html, flags=re.I
    )
    html = re.sub(
        r'<meta\b(?=[^>]*\bproperty=["\']og:site_name["\'])[^>]*>', "", html, flags=re.I
    )
    html = re.sub(
        r'<meta\b(?=[^>]*\bname=["\']twitter:card["\'])[^>]*>', "", html, flags=re.I
    )
    html = re.sub(
        r'<link\b(?=[^>]*\bhref=["\']/assets/wrestlewire-brand\.css[^"\']*["\'])[^>]*>',
        "", html, flags=re.I
    )

    head = update_block(html, BRAND_HEAD_START, BRAND_HEAD_END, head_tags())
    if head is not None:
        html = head
    else:
        html = re.sub(
            r'</head\s*>',
            BRAND_HEAD_START + head_tags() + BRAND_HEAD_END + "\n" + organization_ld() + "</head>",
            html, count=1, flags=re.I
        )

    # Website previews use the official logo; editorial article hero-photo previews
    # remain as the original, so the photography in each article is not displaced.
    is_home = path.name == "index.html" and path.parent == ROOT
    is_hindi = path.relative_to(ROOT).parts[0] == "hi"
    has_og_image = bool(re.search(r'<meta\b(?=[^>]*\bproperty=["\']og:image["\'])', html, re.I))
    if is_home or not has_og_image:
        social_tag = '<meta property="og:image" content="' + SOCIAL + '">'
        if has_og_image:
            html = re.sub(r'<meta\b(?=[^>]*\bproperty=["\']og:image["\'])[^>]*>', social_tag, html, count=1, flags=re.I)
        else:
            html = re.sub(r'</head\s*>', social_tag + "</head>", html, count=1, flags=re.I)
    if not re.search(r'<meta\b(?=[^>]*\bname=["\']twitter:image["\'])', html, re.I):
        html = re.sub(
            r'</head\s*>',
            '<meta name="twitter:image" content="' + SOCIAL + '">' + "</head>",
            html, count=1, flags=re.I
        )
    html = add_sitewide_structured_data(html)

    if is_home:
        # The exact chosen logo now replaces the old cartoon-mask wordmark.
        new_anchor = (
            '<a href="/" class="logo ww-official-home-logo" aria-label="WrestleWire homepage">'
            '<img class="ww-home-official-image" src="' + ASSET + '" '
            'alt="WrestleWire official championship-belt logo" '
            'width="600" height="433" decoding="async"></a>'
        )
        pattern = r'<a\b[^>]*\bclass=["\']logo(?:\s+ww-official-home-logo)?["\'][^>]*>[\s\S]*?</a>'
        html, matches = re.subn(pattern, new_anchor, html, count=1, flags=re.I)
        if matches != 1:
            raise ValueError("Homepage brand anchor not found")
    else:
        existing = update_block(html, BODY_START, BODY_END, brand_bar(is_hindi))
        if existing is not None:
            html = existing
        else:
            html = re.sub(
                r'(<body\b[^>]*>)',
                lambda m: m.group(1) + "\n" + BODY_START + brand_bar(is_hindi) + BODY_END + "\n",
                html, count=1, flags=re.I
            )

    if re.search(r'<footer\b', html, re.I):
        existing = update_block(html, FOOTER_START, FOOTER_END, footer_logo(is_hindi))
        if existing is not None:
            html = existing
        else:
            html = re.sub(
                r'(<footer\b[^>]*>)',
                lambda m: m.group(1) + FOOTER_START + footer_logo(is_hindi) + FOOTER_END,
                html, count=1, flags=re.I
            )
    return html


def apply() -> dict:
    paths = [ROOT / "index.html"]
    paths.extend(sorted(ROOT.glob("**/index.html")))
    # Includes original English pages and their complete /hi/ mirrors.
    if not 450 <= len(paths) <= 1600:
        raise ValueError(f"Expected original site, not {len(paths)} HTML files")
    updated = 0
    types = {"articles": 0, "wrestlers": 0, "news": 0, "other": 0}
    for path in paths:
        if "node_modules" in path.parts or path == ROOT / "index.html" and not path.exists():
            continue
        original = path.read_text(encoding="utf-8")
        transformed = transform_html(original, path)
        if original != transformed:
            path.write_text(transformed, encoding="utf-8")
            updated += 1
        kind = "articles" if "articles" in path.parts else "wrestlers" if "wrestlers" in path.parts else "news" if "news" in path.parts else "other"
        types[kind] += 1

    manifest = ROOT / "manifest.webmanifest"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["icons"] = [
            {"src": "/assets/wrestlewire-icon-192.png", "sizes": "192x192",
             "type": "image/png", "purpose": "any maskable"},
            {"src": "/assets/wrestlewire-icon-512.png", "sizes": "512x512",
             "type": "image/png", "purpose": "any maskable"},
        ]
        manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Official selected logo: checked {len(paths)} pages, updated {updated}; types {types}")
    return {"checked": len(paths), "updated": updated, **types}


if __name__ == "__main__":
    apply()
