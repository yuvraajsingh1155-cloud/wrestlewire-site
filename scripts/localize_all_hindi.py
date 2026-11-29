#!/usr/bin/env python3
"""Free complete English/Hindi static-site localization with Argos offline MT.

Every original URL keeps working; a distinct /hi/<same-path> HTML mirror provides
Hindi page prose, headings, labels, SEO description and image alt text.
Source code, scripts, styles, links, citations, photos, trademarks, numeric data
and English pages remain unchanged except for added language navigation tags.
Human-edited /hi articles are preserved verbatim except new language controls.
Machine versions are noindex until editorial accuracy checks; never claim
they were human translated or publish invented reports.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import re
import sys
from urllib.parse import urlparse, urlunparse
from html import escape

ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="https://wrestlewire-site.yuvraajsingh1155.workers.dev"
CACHE=ROOT/"data"/"hi-translation-cache.json"
DYNAMIC=ROOT/"assets"/"ww-hi-dynamic.json"
SOURCE_HASH="WW_HINDI_SOURCE_SHA256="
SHARED_HEAD='<link rel="stylesheet" href="/assets/ww-language.css"><script defer src="/assets/ww-language.js"></script>'
TAGS_SKIP={"script","style","noscript","code","pre","kbd","samp","textarea","svg","math","iframe"}
SKIP_PATH_PREFIXES=("/assets/","/data/","/.well-known/","/api/","/cdn-cgi/")
ATTRS=("alt","title","aria-label","placeholder")
GLOSSARY={
 "Home":"होम","Latest":"ताज़ा अपडेट","News":"समाचार","Wrestlers":"रेसलर्स",
 "Search":"खोजें","History":"इतिहास","Business":"व्यापार",
 "Results":"परिणाम","Events":"कार्यक्रम","Videos":"वीडियो",
 "Contact":"संपर्क","About":"हमारे बारे में","Privacy":"गोपनीयता",
 "Editorial Policy":"संपादकीय नीति","Read more":"आगे पढ़ें",
 "Read story":"लेख पढ़ें","Share":"शेयर करें","Theme":"थीम",
 "Saved":"सेव किए गए","Save":"सेव करें","English":"अंग्रेज़ी",
 "WWE":"WWE","AEW":"AEW","WrestleWire":"WrestleWire",
 "WRESTLEWIRE":"WRESTLEWIRE","CM Punk":"CM Punk",
 "Roman Reigns":"Roman Reigns","Cody Rhodes":"Cody Rhodes",
 "Rhea Ripley":"Rhea Ripley","Seth Rollins":"Seth Rollins",
 "Kenny Omega":"Kenny Omega","Rey Mysterio":"Rey Mysterio",
 "MJF":"MJF","WWE + AEW":"WWE + AEW",
}
HAND_TRANSLATIONS={
 "hi/articles/wwe-vs-aew-revenue/index.html",
 "hi/articles/wrestling-attendance-guide/index.html",
 "hi/articles/lucha-libre-masks-history/index.html",
 "hi/articles/wwe-smackdown-rumor-check/index.html",
}
IGNORED_HTML={"offline.html"}
SPECIAL_FILES={"index.html","offline.html"}
PROPER_TERMS=re.compile(r"^(?:WWE|AEW|NJPW|TNA|WrestleWire|[A-Z0-9\s./+#-]{1,3}|https?://\S+)$")
HAS_ENGLISH=re.compile(r"[A-Za-z]{2,}")
NO_TRANSLATE_IF=re.compile(r"^(?:[-+|•/–—⋅:.,!?*~=()\d ]+|[A-Fa-f0-9]{20,}|#[A-Fa-f0-9]{3,8})$")
IGNORE_ATTR={"href","src","srcset","poster","data-href","data-src","content","style","class","id"}
BATCH_FILES=800

def collect_originals():
    found=[ROOT/"index.html"]
    found+=sorted(p for p in ROOT.glob("**/index.html")
                  if "hi" not in p.relative_to(ROOT).parts
                  and ".github" not in p.parts
                  and "node_modules" not in p.parts)
    return list(dict.fromkeys(found))

def sitepath(p):
    rel=p.relative_to(ROOT).as_posix()
    return "/" if rel=="index.html" else "/"+rel.removesuffix("index.html")

def hi_target(src):
    rel=src.relative_to(ROOT)
    return ROOT/"hi"/rel

def localize_href(href):
    if not href or href.startswith("#") or href.startswith("//"): return href
    if re.match(r"^(?:mailto:|tel:|javascript:|data:)",href,re.I): return href
    if not href.startswith("/"): return href
    if href=="/":return "/hi/"
    if href.startswith("/hi/") or href.startswith(SKIP_PATH_PREFIXES):return href
    if re.search(r"\.(?:xml|html|css|js|webmanifest|json|svg|png|ico|jpe?g|webp|gif|pdf)(?:[?#]|$)",href,re.I):return href
    return "/hi"+href

def src_digest(text):
    # Logo revision and route edits retranslate only actually modified HTML pages.
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]

def should_translate(txt, names=set()):
    s=txt.strip()
    return (len(s)>1 and bool(HAS_ENGLISH.search(s))
            and not NO_TRANSLATE_IF.fullmatch(s)
            and not PROPER_TERMS.fullmatch(s)
            and s not in names and s not in ("WWE","AEW","NJPW","WrestleWire")
            and not s.startswith(("http://","https://","//","mailto:"))
            and not (s.count("{")>1 and s.count("}")>1)
            and len(s)<2500)

def translation_engine():
    import argostranslate.package
    import argostranslate.translate
    languages=argostranslate.translate.get_installed_languages()
    en=next((x for x in languages if x.code=="en"),None)
    hi=next((x for x in languages if x.code=="hi"),None)
    if en and hi:return en.get_translation(hi).translate
    print("Installing free, local EN→HI translation model (no paid API)",flush=True)
    argostranslate.package.update_package_index()
    available=argostranslate.package.get_available_packages()
    package=next((p for p in available if p.from_code=="en" and p.to_code=="hi"),None)
    if package is None:raise RuntimeError("Free English-to-Hindi Argos model unavailable; refusing fake translated pages")
    argostranslate.package.install_from_path(package.download())
    languages=argostranslate.translate.get_installed_languages()
    en=next(x for x in languages if x.code=="en")
    hi=next(x for x in languages if x.code=="hi")
    return en.get_translation(hi).translate

def read_cache():
    if not CACHE.exists():return {}
    d=json.loads(CACHE.read_text(encoding="utf-8"))
    return d if isinstance(d,dict) else {}

def write(path,body):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8")==body:return False
    path.write_text(body,encoding="utf-8")
    return True

def add_head(html,site,lang):
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,"html.parser")
    h=soup.head
    if not h:raise ValueError("Missing head on "+site)
    if not any(t.get("src")=="/assets/ww-language.js" for t in h.find_all("script")):
        link=soup.new_tag("link",rel="stylesheet",href="/assets/ww-language.css")
        script=soup.new_tag("script",src="/assets/ww-language.js",defer="")
        h.append(link)
        h.append(script)
    return soup

def add_alternates(soup,site,lang):
    h=soup.head
    for t in h.find_all("link"):
        if t.get("rel")==["alternate"] and t.get("hreflang") in ("en","hi","x-default"):
            t.decompose()
    p=site if site.startswith("/") else "/"+site
    for code,u in [("en",BASE+p),("hi",BASE+"/hi"+p),("x-default",BASE+p)]:
        tag=soup.new_tag("link",rel="alternate",hreflang=code,href=u)
        h.append(tag)
    if lang=="hi":
        if soup.html:soup.html["lang"]="hi"
        for tag in h.find_all("link"):
            if tag.get("rel")==["canonical"]:tag["href"]=BASE+"/hi"+p
        for tag in h.find_all("meta"):
            if tag.get("property")=="og:url":tag["content"]=BASE+"/hi"+p
        if not h.find("meta",attrs={"name":"robots"}):
            h.append(soup.new_tag("meta",attrs={"name":"robots","content":"noindex,follow"}))
        elif h.find("meta",attrs={"name":"robots"}):
            h.find("meta",attrs={"name":"robots"})["content"]="noindex,follow"
        # These pages are machine-translated; leave search indexing disabled
        # until editorial review, rather than auto-indexing bulk translations.
        block=soup.new_tag("meta",attrs={"name":"ww-translation-status","content":"machine-translated; review recommended"})
        h.append(block)

def source_names():
    names=set()
    for file in [ROOT/"data/wrestlers-expanded.json",ROOT/"data/wrestler-editorial-profiles.json"]:
        if not file.exists():continue
        try:array=json.loads(file.read_text(encoding="utf-8"))
        except (ValueError,OSError):continue
        if isinstance(array,list):
            names.update(x["n"] for x in array if isinstance(x,dict) and isinstance(x.get("n"),str))
    return names

def main():
    from bs4 import BeautifulSoup, NavigableString, Comment
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,default=0)
    parser.add_argument("--dry-run",action="store_true")
    options=parser.parse_args()
    originals=collect_originals()
    assert len(originals)>450, f"Unexpectedly few English pages: {len(originals)}"
    translate=translation_engine()
    cache=read_cache()
    names=source_names()
    changed_en=changed_hi=translated=skipped=0
    dynamic={}
    def tr(s):
        nonlocal translated
        s=s.strip()
        if s in GLOSSARY:return GLOSSARY[s]
        if not should_translate(s,names):return s
        if s in cache:return cache[s]
        hi=translate(s)
        if not isinstance(hi,str) or not hi.strip():return s
        cache[s]=hi.strip()
        translated+=1
        return cache[s]
    for i,src in enumerate(originals):
        if options.limit and i>=options.limit:break
        rel=src.relative_to(ROOT).as_posix()
        txt=src.read_text(encoding="utf-8")
        slug=sitepath(src)
        dest=hi_target(src)
        digest=src_digest(txt)
        # New language controls and hreflang on original pages are idempotent.
        # Preserve original English HTML and inline JavaScript byte-for-byte.
        # Only append shared controls and alternate locale metadata before </head>.
        en=txt
        if "/assets/ww-language.js" not in en:
            en=en.replace("</head>",SHARED_HEAD+"</head>",1)
        if f'hreflang="hi" href="{BASE}/hi{slug}"' not in en:
            alt=f'<link rel="alternate" hreflang="hi" href="{BASE}/hi{slug}">'
            alt+=f'<link rel="alternate" hreflang="en" href="{BASE}{slug}">'
            alt+=f'<link rel="alternate" hreflang="x-default" href="{BASE}{slug}">'
            en=en.replace("</head>",alt+"</head>",1)
        if not options.dry_run and write(src,en):changed_en+=1
        if dest.relative_to(ROOT).as_posix() in HAND_TRANSLATIONS:
            # Respect prior human-written Hindi articles; add only language controls.
            hand=add_head(dest.read_text(encoding="utf-8"),slug,"hi")
            if hand.html:hand.html["lang"]="hi"
            add_alternates(hand,slug,"hi")
            # Human translation already existed, its SEO indexing can remain enabled.
            status=hand.head.find("meta",attrs={"name":"ww-translation-status"})
            if status:status.decompose()
            robots=hand.head.find("meta",attrs={"name":"robots"})
            if robots and robots.get("content")=="noindex,follow":robots.decompose()
            if not options.dry_run and write(dest,str(hand)):changed_hi+=1
            skipped+=1
            continue
        if dest.exists() and f"{SOURCE_HASH}{digest}" in dest.read_text(encoding="utf-8"):
            skipped+=1
            continue
        hi=add_head(txt,slug,"hi")
        add_alternates(hi,slug,"hi")
        hi.html["lang"]="hi"
        for m in hi.head.find_all("meta"):
            if m.get("name")=="description" or m.get("property") in ("og:title","og:description","og:image:alt","twitter:title","twitter:description"):
                original=m.get("content","")
                if original and should_translate(original,names):m["content"]=tr(original)
        for a in hi.find_all("a",href=True):
            a["href"]=localize_href(a["href"])
        for element in hi.find_all(True):
            if element.name in TAGS_SKIP:continue
            if element.find_parent(list(TAGS_SKIP)):continue
            for att in ATTRS:
                val=element.get(att)
                if isinstance(val,str) and should_translate(val,names):
                    element[att]=tr(val)
            if element.name in ("meta",):continue
            for node in list(element.find_all(string=True,recursive=False)):
                if isinstance(node,Comment) or not isinstance(node,NavigableString):continue
                t=str(node)
                if not should_translate(t,names):continue
                translated_value=tr(t)
                if translated_value!=t.strip():
                    pad_left=t[:len(t)-len(t.lstrip())]
                    pad_right=t[len(t.rstrip()):]
                    node.replace_with(pad_left+translated_value+pad_right)
        # Never overwrite canonical English article sources, URLs, or actual photo license.
        hi.body.append(Comment(f" {SOURCE_HASH}{digest} "))
        if not options.dry_run and write(dest,str(hi)):changed_hi+=1
        if i%25==0:print(f"Localized {i+1}/{len(originals)}, new texts {translated}, pages {changed_hi}",flush=True)
    # Translate on-screen text also supplied by JS arrays and JSON feeds.
    # Images, URLs, author names, raw JSON and event facts are never changed.
    if not options.dry_run:
        try:
            datafiles=[ROOT/"data/features-100.json",
                       ROOT/"data/source_radar.json",
                       ROOT/"data/wrestler-editorial-profiles.json"]
            fields={"title","summary","description","n","name","s","history","r","tag","category"}
            def gather(node,parent=""):
                if isinstance(node,dict):
                    for k,v in node.items():gather(v,k)
                elif isinstance(node,list):
                    for value in node:gather(value,parent)
                elif isinstance(node,str) and parent in fields and should_translate(node,names):
                    if len(node)<360:tr(node)
            for file in datafiles:
                if file.exists():gather(json.loads(file.read_text(encoding="utf-8")))
        except (ValueError,OSError) as ex:
            print("Dynamic dictionary source read warning:",type(ex).__name__,flush=True)
        for en,translation in {**cache,**GLOSSARY}.items():
            if 1<len(en)<170 and en!=translation and en.count("\n")<1:
                dynamic[en]=translation
        if write(DYNAMIC,json.dumps(dynamic,ensure_ascii=False,separators=(",",":"))):print("Updated Hindi dynamic dictionary:",len(dynamic))
        write(CACHE,json.dumps(cache,ensure_ascii=False,separators=(",",":")))

    print(f"PASS: {len(originals)} original English HTML files; {changed_hi} Hindi mirror pages updated; {changed_en} English pages received language switch; {skipped} unchanged or human-curated; {translated} new phrase translations",flush=True)
    if options.limit==0 and not options.dry_run:
        all_targets=[hi_target(p) for p in originals]
        missing=[str(p.relative_to(ROOT)) for p in all_targets if not p.is_file()]
        assert not missing,"Missing Hindi mirror pages: "+", ".join(missing[:8])
        assert len(all_targets)==len(set(all_targets))

if __name__=="__main__":
    main()
