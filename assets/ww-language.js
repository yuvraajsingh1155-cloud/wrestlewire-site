/* WrestleWire bilingual navigation; no paid translation endpoint or account. */
(()=>{"use strict";
const language=location.pathname==="/hi"||location.pathname.startsWith("/hi/")?"hi":"en";
const KEY="ww.language";
function englishPath(){if(language==="hi"){const p=location.pathname.slice(3);return p||"/"}return location.pathname}
function hindiPath(){const p=englishPath();return "/hi"+(p.startsWith("/")?p:"/"+p)}
function matchPath(){return language==="hi"?englishPath():hindiPath()}
function setPreference(v){try{localStorage.setItem(KEY,v)}catch{}}
function switchLanguage(){setPreference(language==="hi"?"en":"hi");location.assign(matchPath()+location.search+location.hash)}
function insertSwitcher(){if(document.querySelector("[data-ww-language-switcher]"))return;
const area=document.createElement("nav");area.className="ww-language-switcher";area.setAttribute("data-ww-language-switcher","");area.setAttribute("aria-label",language==="hi"?"भाषा बदलें":"Change language");
const label=document.createElement("span");label.textContent=language==="hi"?"वेबसाइट की भाषा":"Website language";
const btn=document.createElement("button");btn.type="button";btn.className="ww-language-option";btn.textContent=language==="hi"?"English":"हिंदी";btn.setAttribute("aria-label",language==="hi"?"Switch this page to English":"इस पेज को हिंदी में पढ़ें");btn.addEventListener("click",switchLanguage);
const indicator=document.createElement("span");indicator.className="ww-language-active";indicator.textContent=language==="hi"?"हिंदी ✓":"English ✓";
area.append(label,indicator,btn);
document.body.append(area);
}
function routeLink(anchor){const href=anchor.getAttribute("href");if(!href||href[0]==="#"||href.startsWith("//")||/^(mailto:|tel:|javascript:|data:)/i.test(href))return null;
let url;try{url=new URL(href,location.href)}catch{return null}
if(url.origin!==location.origin||!/^https?:$/.test(url.protocol))return null;
if(/\.(?:css|js|json|png|jpe?g|svg|webp|ico|xml|pdf|webmanifest)(?:$|[?#])/i.test(url.pathname))return null;
if(language==="hi"&&!url.pathname.startsWith("/hi/")){url.pathname="/hi"+url.pathname;return url}
if(language==="en"&&url.pathname.startsWith("/hi/"))return url;
return null}
function hijackInLanguage(e){if(language!=="hi"||e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
const target=e.target.closest?.("a[href]");if(!target||target.target==="_blank"||target.hasAttribute("download"))return;
const alternate=routeLink(target);if(alternate){e.preventDefault();location.assign(alternate.toString())}}
async function dynamicTranslations(){if(language!=="hi")return;
let map={};try{const response=await fetch("/assets/ww-hi-dynamic.json",{cache:"force-cache"});if(response.ok)map=await response.json()}catch{}
const values=new Map(Object.entries(map));
function translateNodes(root){const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
for(const n of nodes){const p=n.parentElement;if(!p||p.closest("script,style,noscript,code,pre,textarea,[translate='no'],[data-no-translate],.ww-language-switcher"))continue;const s=n.textContent,trimmed=s.trim();if(!trimmed)continue;let translated=values.get(trimmed);if(!translated)continue;
const prefix=s.match(/^\s*/)?.[0]||"",suffix=s.match(/\s*$/)?.[0]||"";if(translated!==trimmed)n.textContent=prefix+translated+suffix;}
for(const node of (root.querySelectorAll?root.querySelectorAll("[placeholder],[title],[aria-label],[alt]"):[])){for(const attr of ["placeholder","title","aria-label","alt"]){const v=node.getAttribute(attr);const t=v&&values.get(v.trim());if(t)node.setAttribute(attr,t)}}
}
translateNodes(document.body);
let pending=false;const observer=new MutationObserver(()=>{if(pending)return;pending=true;requestAnimationFrame(()=>{pending=false;translateNodes(document.body)})});
observer.observe(document.body,{subtree:true,childList:true,characterData:true});
}
function start(){document.documentElement.setAttribute("lang",language);insertSwitcher();document.addEventListener("click",hijackInLanguage,true);dynamicTranslations()}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start,{once:true});else start();
})();
