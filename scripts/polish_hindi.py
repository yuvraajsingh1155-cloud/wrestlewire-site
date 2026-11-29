#!/usr/bin/env python3
"""Hindi editorial terminology pass over machine translated, static WrestleWire pages.

Corrects high-visibility mistranslations while preserving wrestler identities,
link URLs, original logos, photo rights, CSS, JS and English canonical pages.
Runs after free Argos EN->HI localization, before the site is published.
"""
from __future__ import annotations
import json
import pathlib
from bs4 import BeautifulSoup, NavigableString, Comment

ROOT=pathlib.Path(__file__).resolve().parents[1]
IGNORE={"script","style","noscript","code","pre","textarea","svg","math","iframe"}
WORDING=[
 ("Fight. FALLOUT. Facts. Inspiration of the world.","हर मुकाबला। हर कहानी। हर तथ्य। स्वतंत्र रेसलिंग पत्रकारिता।"),
 ("पश्चिम तार","WrestleWire"),
 ("वेस्टार","WrestleWire"),
 ("WrestleWire (WrestleWire)","WrestleWire"),
 ("सरकारी स्रोत रडार","आधिकारिक स्रोत रडार"),
 ("सरकारी स्रोत","आधिकारिक स्रोत"),
 ("सरकारी प्रकाशक","आधिकारिक प्रकाशक"),
 ("To make a search.","खोजें"),
 ("The name of the name.","समाचार की पूरी दुनिया"),
 ("The promotions.","सीधे WWE और AEW से"),
 ("To break the story.","रेसलिंग की हर बड़ी कहानी"),
 ("ARCHIVAL EDITORIAL FEATURE","ऐतिहासिक विश्लेषण लेख"),
 ("READ ORIGINAL FEATURE","पूरा विश्लेषण पढ़ें"),
 ("Read original feature","पूरा विश्लेषण पढ़ें"),
 ("READ THE STORY","पूरा लेख पढ़ें"),
 ("All 20 stories","सभी 20 लेख"),
 ("All 20 Stories","सभी 20 लेख"),
 ("All 20","सभी 20"),
 ("WWE NEWS & HISTORY","WWE समाचार और इतिहास"),
 ("AEW NEWS & CULTURE","AEW समाचार और संस्कृति"),
 ("Beyond the bell","रिंग के पार"),
 ("BEYOND THE BELL","रिंग के पार"),
 ("SEARCH रिंग।","रेसलिंग में खोजें"),
 ("20 REAL-PHOTO WRESTLING STORIES","20 वास्तविक तस्वीरों वाली रेसलिंग कहानियाँ"),
 ("REAL PEOPLE. REAL WRESTLING PHOTOS.","असली रेसलर्स। असली रेसलिंग तस्वीरें।"),
 ("By WrestleWire Editorial","WrestleWire संपादकीय टीम द्वारा"),
 ("WrestleWire Editorial","WrestleWire संपादकीय टीम"),
 ("लगभग। 3-4 मिनट पढ़ा","लगभग 3–4 मिनट का लेख"),
 ("Photo rights","फोटो के अधिकार"),
 ("Career Profile","करियर प्रोफाइल"),
 ("CARRIER PROFILE","करियर प्रोफाइल"),
 ("कैरियर एसोसिएशन","करियर से जुड़े संगठन"),
 ("कैरियर प्रोफाइल","करियर प्रोफाइल"),
 ("रेसलिंग स्टाइल","रेसलिंग शैली"),
 ("एमजीएफ","MJF"),
 ("एईडब्ल्यू","AEW"),
 ("वडब्ल्यूई","WWE"),
 ("सर्व स्ट्राइकलैंड","Swerve Strickland"),
 ("सेर्व स्ट्रिकलैंड","Swerve Strickland"),
 ("Serve Strickland","Swerve Strickland"),
 ("कोडी रोड्स","Cody Rhodes"),
 ("कॉडी रोड्स","Cody Rhodes"),
 ("रोमन रीग्न्स","Roman Reigns"),
 ("रोमन रेन्स","Roman Reigns"),
 ("सेठ रोलिंस","Seth Rollins"),
 ("रेसलेमेनिया","WrestleMania"),
 ("व्रेसलेमेनिया","WrestleMania"),
 ("मूल सुविधा","मूल लेख"),
 ("रेसलर्स A-Z","रेसलर्स A–Z"),
 ("Open verified publisher page","आधिकारिक स्रोत खोलें"),
 ("सत्यापित प्रकाशक पृष्ठ खोलें","आधिकारिक स्रोत खोलें"),
 ("Search this website","इस वेबसाइट पर खोजें"),
 ("Search the ring","रेसलिंग में खोजें"),
 ("Read in English","अंग्रेज़ी में पढ़ें"),
 ("Read more","और पढ़ें"),
 ("Picture not verified","फोटो का लाइसेंस अभी सत्यापित नहीं"),
 ("यह नया समाचार नहीं है","यह ऐतिहासिक लेख है, ताज़ा समाचार नहीं"),
]
# Longest matches first, without speculative rewrite of any match fact.
WORDING=sorted(WORDING,key=lambda x:len(x[0]),reverse=True)

def refine(txt):
    if not isinstance(txt,str):return txt
    for before,after in WORDING:
        if before in txt:txt=txt.replace(before,after)
    return txt

def process_page(path):
    raw=path.read_text(encoding="utf-8")
    # Fast skip avoids reparsing unrelated documents.
    if not any(old in raw for old,_ in WORDING) and "ww-logo" not in raw and "पश्चिम" not in raw:return False
    soup=BeautifulSoup(raw,"html.parser")
    for element in soup.find_all(True):
        if element.name in IGNORE or element.find_parent(list(IGNORE)):continue
        for att in ("alt","title","placeholder","aria-label"):
            original=element.get(att)
            if isinstance(original,str):
                updated=refine(original)
                if updated!=original:element[att]=updated
        if element.name=="meta" and (element.get("name") in {"description"} or element.get("property") in {"og:title","og:description","og:image:alt"}):
            orig=element.get("content")
            if isinstance(orig,str):
                updated=refine(orig)
                if updated!=orig:element["content"]=updated
        for child in list(element.find_all(string=True,recursive=False)):
            if isinstance(child,Comment) or not isinstance(child,NavigableString):continue
            original=str(child)
            updated=refine(original)
            if updated!=original:child.replace_with(updated)
    # The original visual header spells the brand as WRESTLE<b>WIRE</b>.
    # HTML translation operates on separate text nodes and can turn the two halves
    # into "पश्चिम" + "तार". Restore the approved brand, never rewrite the image.
    for brand in soup.select("a.ww-logo, a.archive-brand, header a"):
        combined=brand.get_text("",strip=True).replace(" ","").lower()
        if combined not in {"पश्चिमतार","wrestlewire","वेस्टलेवायर","वेस्टलवायर","wrestlewire."}:continue
        bold=brand.find("b") or brand.find("span")
        if bold:
            for direct in list(brand.children):
                if isinstance(direct,NavigableString) and direct.strip():
                    direct.replace_with("WRESTLE")
            bold.string="WIRE"
    # These editorial hero phrases were split by inline <span> markup.
    for title in soup.find_all("h1"):
        if "REAL-PHOTO" in title.get_text(" ",strip=True) and "WRESTLING STORIES" in title.get_text(" ",strip=True):
            for direct in list(title.children):
                if isinstance(direct,NavigableString) and "REAL-PHOTO" in str(direct):
                    direct.replace_with("20 असली तस्वीरों वाली ")
            for span in title.find_all("span"):
                if "WRESTLING STORIES" in span.get_text(" ",strip=True):
                    span.string="रेसलिंग कहानियाँ"
    # Translate common isolated navigation labels on the four manually authored
    # Hindi pages without altering proper names embedded in longer source text.
    exact={"Home":"होम","Latest":"ताज़ा अपडेट","Wrestlers":"रेसलर्स",
           "Search":"खोजें","Share":"शेयर करें","Save":"सेव करें",
           "Theme":"थीम","Results":"परिणाम","Events":"कार्यक्रम",
           "Read story":"लेख पढ़ें","All 20 stories":"सभी 20 लेख"}
    for element in soup.find_all(["a","button","span","option"]):
        if element.find(True):continue
        s=element.get_text(strip=True)
        if s in exact:element.string=exact[s]
    value=str(soup)
    if value==raw:return False
    path.write_text(value,encoding="utf-8")
    return True

def main():
    pages=sorted((ROOT/"hi").glob("**/index.html"))
    assert len(pages)>=500,"Hindi site mirror was not generated yet"
    changed=sum(bool(process_page(p)) for p in pages)
    dictionary=ROOT/"assets"/"ww-hi-dynamic.json"
    if dictionary.exists():
        d=json.loads(dictionary.read_text(encoding="utf-8"))
        d={key:refine(val) if isinstance(val,str) else val for key,val in d.items()}
        dictionary.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print(f"Polished Hindi editorial terms across {changed}/{len(pages)} pages, preserving links and source attributions")

if __name__=="__main__":
    main()
