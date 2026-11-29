# WrestleWire Hindi + English — Full Website Language Release
Release: 29 November 2026

Successful initial GitHub run: https://github.com/yuvraajsingh1155-cloud/wrestlewire-site/actions/runs/46223155935

## What is covered

The first successful translation run mapped 526 original English HTML routes to 526 matching Hindi routes. It covers the homepage, all 130 article pages, the 349-wrestler directory and profile collection, news briefs, WWE and AEW hubs, results/events/championships reference pages, search, video page, policies and photo credits.

An English page /articles/example/ has a corresponding Hindi route /hi/articles/example/. The persistent Hindi/English switcher is installed in all original pages and translations, and links on Hindi pages route to other Hindi versions.

The original championship-belt logo, photographs, attribution links, source URLs, scripts and English originals are protected. Four existing hand-written Hindi articles are retained instead of being machine-translated over.

## Zero-extra-cost translation

Full translation is built with the open-source Argos English-to-Hindi offline model on GitHub Actions. No paid translation API or credit card was configured. A once-daily best-effort workflow and relevant source-change triggers keep later additions in sync. See scripts/localize_all_hindi.py, assets/ww-language.js, assets/ww-language.css and .github/workflows/full-hindi-site.yml.

Dynamic article previews and other known JavaScript-generated labels are mapped through the generated assets/ww-hi-dynamic.json dictionary, which contains 2,504 text entries at initial rollout.

Editorial corrections for recurring terminology are handled by scripts/polish_hindi.py, without changing source facts or URLs.

## Translation quality and search

Most new Hindi pages were produced by machine translation. Errors can occur and must be professionally reviewed before claiming human editorial translation. Bulk-translated pages are intentionally marked noindex,follow, while already existing four manually authored Hindi article pages retain indexing eligibility. Hindi pages have their own canonical URLs and reciprocal hreflang information. Automated translation is not proof of factual verification.

Future newly added news metadata may not be translated until the next successful synchronization.

## Links

Hindi homepage: https://wrestlewire-site.yuvraajsingh1155.workers.dev/hi/
Hindi wrestler directory: https://wrestlewire-site.yuvraajsingh1155.workers.dev/hi/wrestlers/
Hindi photo stories: https://wrestlewire-site.yuvraajsingh1155.workers.dev/hi/photo-stories/
English homepage: https://wrestlewire-site.yuvraajsingh1155.workers.dev/

Existing public-site and hosting usage limits apply. No additional paid service was activated for this rollout.
