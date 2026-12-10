# sangimignanoguide.com — build notes

- Rebuild: `pip install markdown && python3 build.py` → writes `public/` (Cloudflare Pages output dir = `public`, no build command).
- Content: `content/<lang>/NN-slug.md` (front matter: slug, seo_title, meta). EN master + RU so far; other languages (es fr de it pl) get published automatically once `content/<lang>/` exists. No PT: the guide has no Portuguese version.
- Bókun: channel `3108d9b6-0226-4eb4-bcd9-02932d672530`, experience `1065341` (tuscanyt1). Every `[text](#audio)` in Markdown becomes a Bókun opener; `&lang=` added on non-EN pages. Loader is lazy (first interaction or 3 s); a first click before the engine is ready is caught and replayed (mobile first-tap fix) with a 5 s fallback to the full checkout page.
- Language switcher / hreflang / sitemap list only languages that exist for that page.
- Facts verified Dec 2026: see `content/facts.md`. Annual re-check: Dec 2027.
- Images: tuscanyt1 promo photos from touringbee.com (our own product images).
- Analytics: GA4 via Cloudflare Zaraz on the zone — no code in the site.
