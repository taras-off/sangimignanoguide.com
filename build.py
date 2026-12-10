#!/usr/bin/env python3
"""Static site generator for sangimignanoguide.com.

Sources:  content/<lang>/NN-slug.md   (front matter + Markdown, EN master + localizations)
Output:   public/                     (Cloudflare Pages build output directory)

Rebuild:  python3 build.py
Only languages present in content/ are published; the language switcher, hreflang
and sitemap list only those, so we never link to an unpublished page.
"""
import re, os, json, glob, html, datetime
import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(ROOT, 'public')
BASE = 'https://sangimignanoguide.com'
CHANNEL = '3108d9b6-0226-4eb4-bcd9-02932d672530'
PRODUCT = '1065341'
TODAY = '2026-12-10'

ALL_LANGS = ['en', 'es', 'fr', 'de', 'it', 'pl', 'ru']   # guide exists in these 7 (no PT)
LANGS = [l for l in ALL_LANGS if os.path.isdir(os.path.join(ROOT, 'content', l))]
LANG_NAME = {'en': 'English', 'es': 'Español', 'fr': 'Français', 'de': 'Deutsch', 'it': 'Italiano', 'pl': 'Polski', 'ru': 'Русский'}

TB_PRODUCT = {
    'en': 'https://touringbee.com/product/san-gimignano-town-tour/',
    'es': 'https://touringbee.com/es/product/recorrido-a-pie-por-la-ciudad-de-san-gimignano/',
    'fr': 'https://touringbee.com/fr/product/visite-de-la-ville-de-san-gimignano/',
    'de': 'https://touringbee.com/de/product/stadtrundfahrt-in-san-gimignano/',
    'it': 'https://touringbee.com/product/tour-della-citta-di-san-gimignano/',
    'pl': 'https://touringbee.com/pl/product/wycieczka-po-miescie-san-gimignano/',
    'ru': 'https://touringbee.com/ru/product/peshehodnaya-ekskursiya-po-san-dzhiminyano/',
}

# ---------------------------------------------------------------- UI strings
T = {
 'en': dict(brand_a='San Gimignano', brand_b='Guide', guides='Guides', all_guides='All guides',
   buy='Buy the audio guide — €9.99', buy_short='Buy €9.99', pass_btn='San Gimignano Pass tickets', trips_btn='Tours & day trips',
   listen='Listen to a preview', home='Home', byline='By Eugene, TouringBee · Updated December 2026',
   toc='On this page', faq='FAQ', sticky_title='San Gimignano audio guide', sticky_sub='· 15 stops · offline · 7 languages',
   card_h='Walking San Gimignano on your own?',
   card_p='Our self-guided audio walk starts at Porta San Giovanni and ends at the ruins of the Rocca fortress: 15 stops past the walls, the towers, the Palazzo Comunale and the Duomo, with GPS and about an hour of stories you start yourself. Map, GPS and audio work offline once downloaded. Entry tickets are not included.',
   card_meta='€9.99 · 15 stops · ~1 h of audio · EN, ES, FR, DE, IT, PL, RU',
   explore='Explore', legal='Legal', contact='Contact', languages='Languages', privacy='Privacy Policy',
   terms='Terms of Use', disclosure='Affiliate Disclosure', all_tours='All TouringBee tours', app='The audio guide',
   footer_note='This website is independent and is not affiliated with the Comune di San Gimignano, the Musei Civici or the Opera della Collegiata.',
   aff_line='Some links on this page are affiliate links: if you book through them we may earn a commission at no extra cost to you. Our own audio guide is sold directly.',
   guides_title='San Gimignano guides', guides_h1='All San Gimignano guides', guides_desc='Every guide on this site: tickets, timing, getting there, what to see and how to walk San Gimignano on your own.',
   nf_title='Page not found', nf_p='This page does not exist. Start from the complete guide:',
   preview_cap='A 30-second preview of the San Gimignano audio guide (English).',
 ),
 'ru': dict(brand_a='San Gimignano', brand_b='Guide', guides='Статьи', all_guides='Все статьи',
   buy='Купить аудиогид — €9,99', buy_short='Купить €9,99', pass_btn='Билеты San Gimignano Pass', trips_btn='Экскурсии и поездки',
   listen='Послушать фрагмент', home='Главная', byline='Евгений, TouringBee · обновлено в декабре 2026',
   toc='Содержание', faq='Вопросы и ответы', sticky_title='Аудиогид по Сан-Джиминьяно', sticky_sub='· 15 точек · офлайн · на русском',
   card_h='Гуляете по Сан-Джиминьяно сами?',
   card_p='Наша аудиопрогулка начинается у ворот Порта-Сан-Джованни и заканчивается у руин крепости Рокка: 15 точек вдоль стен, мимо башен, Палаццо Комунале и собора, с GPS и примерно часом рассказов, которые вы включаете сами. После загрузки карта, GPS и аудио работают офлайн. Входные билеты не включены.',
   card_meta='€9,99 · 15 точек · ~1 ч аудио · есть на русском',
   explore='Разделы', legal='Документы', contact='Контакты', languages='Языки', privacy='Политика конфиденциальности',
   terms='Условия использования', disclosure='Партнёрские ссылки', all_tours='Все туры TouringBee', app='Аудиогид',
   footer_note='Сайт независимый и не связан с муниципалитетом Сан-Джиминьяно, Musei Civici или Opera della Collegiata.',
   aff_line='Часть ссылок на странице партнёрские: если вы бронируете по ним, мы можем получить комиссию без доплаты с вашей стороны. Наш аудиогид продаётся напрямую.',
   guides_title='Статьи о Сан-Джиминьяно', guides_h1='Все статьи о Сан-Джиминьяно', guides_desc='Все статьи сайта: билеты, когда ехать, как добраться, что посмотреть и как пройти Сан-Джиминьяно самостоятельно.',
   nf_title='Страница не найдена', nf_p='Такой страницы нет. Начните с полного путеводителя:',
   preview_cap='Фрагмент аудиогида по Сан-Джиминьяно на русском (30 секунд).',
 ),
}

# image placement: (slug key, after H2 containing text) -> image
IMG = {
 'skyline':  ('skyline-768.webp', 768, 512),
 'hill':     ('hill-olives-1024.webp', 1024, 683),
 'duomo':    ('piazza-duomo-towers-1024.webp', 1024, 683),
 'piazza':   ('piazza-1024.webp', 1024, 683),
 'arch':     ('arch-tower-1024.webp', 1024, 683),
}
ALT = {
 'en': {'hill': 'San Gimignano on its hill above olive groves', 'duomo': 'Medieval towers in the centre of San Gimignano',
        'piazza': 'A square in the old town of San Gimignano, with a tower behind', 'arch': 'Looking through a stone arch towards a tower in San Gimignano',
        'skyline': 'The towers of San Gimignano above the Tuscan hills'},
 'ru': {'hill': 'Сан-Джиминьяно на холме над оливковыми рощами', 'duomo': 'Средневековые башни в центре Сан-Джиминьяно',
        'piazza': 'Площадь в старом городе Сан-Джиминьяно с башней', 'arch': 'Вид через каменную арку на башню в Сан-Джиминьяно',
        'skyline': 'Башни Сан-Джиминьяно над тосканскими холмами'},
}
# for each article: list of (h2 index after which to place image, image key). Placed next to related text only.
PLACE = {
 '':  [(1, 'hill'), (3, 'piazza')],                                   # pillar: after "why worth it", after "what to see"
 'san-gimignano-self-guided-walking-tour': [(1, 'arch'), (3, 'duomo')],# after "why audio", after "three things"
 'san-gimignano-tickets': [(1, 'duomo')],                               # after "what the Pass covers"
 'how-to-visit-san-gimignano': [(2, 'piazza')],
 'things-to-see-in-san-gimignano': [],                                 # sight-specific photos placed by keyword below
 'san-gimignano-guided-vs-self-guided-tour': [(4, 'arch')],
 'best-time-to-visit-san-gimignano': [(1, 'hill')],
 'how-to-get-to-san-gimignano': [(7, 'hill')],
}

# ---------------------------------------------------------------- helpers
def path_for(lang, slug):
    s = f'{slug}/' if slug else ''
    return f'/{s}' if lang == 'en' else f'/{lang}/{s}'

def bokun(lang, cls='btn bokunButton', text=None, campaign='article'):
    q = f'?lang={lang}' if lang != 'en' else ''
    src = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{PRODUCT}?partialView=1' + (f'&amp;lang={lang}' if lang != 'en' else '')
    href = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{PRODUCT}{q}'
    return f'<a class="{cls}" href="{href}" data-src="{src}">{text or T[lang]["buy"]}</a>'

def parse(fn):
    s = open(fn, encoding='utf-8').read()
    fm, body = re.match(r'---\n(.*?)\n---\n(.*)', s, re.S).groups()
    meta = {}
    for line in fm.splitlines():
        m = re.match(r'(\w+):\s*"(.*?)"', line)
        if m: meta[m.group(1)] = m.group(2)
        else:
            m = re.match(r'(\w+):\s*(\S.*)$', line)
            if m: meta.setdefault(m.group(1), m.group(2).split('#')[0].strip().strip('"'))
    body = re.split(r'\n### (PRODUCTION NOTES|ЗАМЕТКИ ДЛЯ РЕДАКТОРА)', body)[0]
    body = re.sub(r'\n---\s*$', '\n', body.rstrip()) + '\n'
    slug = meta['slug'].strip('/')
    if slug.startswith(('ru', 'es', 'fr', 'de', 'it', 'pl')):
        slug = slug.split('/', 1)[1] if '/' in slug else ''
    meta['slug'] = slug
    return meta, body

def slugify(t):
    t = re.sub(r'<[^>]+>', '', t).lower()
    tr = str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'c','ч':'ch','ш':'sh','щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'})
    t = t.translate(tr)
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:60]

def text_of(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()

# ---------------------------------------------------------------- body transform
def transform(body_md, lang, slug):
    h = markdown.markdown(body_md, extensions=['tables', 'sane_lists'])
    # H1 comes out of the hero, remove it from the body
    m = re.search(r'<h1>(.*?)</h1>', h, re.S); h1 = text_of(m.group(1)) if m else ''
    h = re.sub(r'<h1>.*?</h1>\s*', '', h, count=1, flags=re.S)
    h = h.replace('<hr />', '')
    # audio-guide links -> Bókun openers (inline) ; CTA-only paragraphs -> button
    def cta(m):
        txt = m.group(1)
        return f'<p class="ctawrap">{bokun(lang, "btn bokunButton", txt)}</p>'
    h = re.sub(r'<p><a href="#audio">(.*?)</a></p>', cta, h)
    h = re.sub(r'<a href="#audio">(.*?)</a>',
               lambda m: bokun(lang, 'bokunButton inlinebuy', m.group(1)).replace('<a ', '<a target="_blank" rel="noopener" ', 1), h)
    # internal links: localize
    if lang != 'en':
        h = re.sub(r'href="/(?!' + lang + r'/)', f'href="/{lang}/', h)
    # external links
    def ext(m):
        url = m.group(1)
        if 'bokun.io' in url: return m.group(0)
        sponsored = any(k in url for k in ('tiqets.com', 'getyourguide.com', 'booking.com', 'headout.com'))
        rel = 'noopener sponsored' if sponsored else 'noopener'
        return f'<a href="{url}" target="_blank" rel="{rel}"'
    h = re.sub(r'<a href="(https?://[^"]+)"', ext, h)
    # tables
    h = h.replace('<table>', '<div class="tablewrap"><table class="cmp">').replace('</table>', '</table></div>')
    h = re.sub(r'<thead>\s*<tr>\s*(<th>\s*</th>\s*)+</tr>\s*</thead>', '', h)   # empty header rows (key/value tables)
    # quick answer box: first paragraph starting with bold "Quick answer:"/"Коротко:"
    h = re.sub(r'<p><strong>(Quick answer:|Коротко:)</strong>(.*?)</p>',
               r'<div class="quick"><p><strong>\1</strong>\2</p></div>', h, count=1, flags=re.S)
    # H2 ids + ToC + FAQ
    toc = []
    def hid(m):
        t = m.group(1); i = slugify(t)
        toc.append((i, text_of(t)))
        return f'<h2 id="{i}">{t}</h2>'
    h = re.sub(r'<h2>(.*?)</h2>', hid, h)
    # FAQ: paragraphs "<strong>Q?</strong>\nA" inside the FAQ section
    faq = []
    fm = re.search(r'(<h2 id="[^"]+">(FAQ|Вопросы и ответы)</h2>)(.*?)(?=<h2 )', h, re.S)
    if fm:
        block = fm.group(3); items = []
        for q, a in re.findall(r'<p><strong>(.*?)</strong>\s*(.*?)</p>', block, re.S):
            faq.append((text_of(q), text_of(a)))
            items.append(f'<details class="faq"><summary>{q}</summary><p>{a.strip()}</p></details>')
        h = h.replace(fm.group(0), fm.group(1) + '\n' + '\n'.join(items) + '\n')
    # images after the n-th H2 section (before the next H2)
    places = PLACE.get(slug, [])
    if slug == 'things-to-see-in-san-gimignano':
        places = []
    parts = re.split(r'(?=<h2 id=)', h)
    for idx, key in sorted(places, reverse=True):
        if idx < len(parts):
            fn, w, hh = IMG[key]
            parts[idx] += f'<figure><img src="/img/{fn}" width="{w}" height="{hh}" loading="lazy" decoding="async" alt="{ALT[lang][key]}"></figure>\n'
    h = ''.join(parts)
    if slug == 'things-to-see-in-san-gimignano':
        # put photos beside the sections they show
        for marker, key in (('<h2 id="4-piazza-del-duomo">', 'duomo'), ('<h2 id="4-pyacca-del-duomo">', 'duomo'),
                            ('<h2 id="3-piazza-della-cisterna">', 'arch'), ('<h2 id="3-pyacca-della-chisterna">', 'arch')):
            if marker in h:
                fn, w, hh = IMG[key]
                h = h.replace(marker, f'<figure><img src="/img/{fn}" width="{w}" height="{hh}" loading="lazy" decoding="async" alt="{ALT[lang][key]}"></figure>\n' + marker, 1)
    # product card before FAQ (or at end)
    card = product_card(lang)
    faq_h2 = re.search(r'<h2 id="[^"]+">(FAQ|Вопросы и ответы)</h2>', h)
    h = h[:faq_h2.start()] + card + h[faq_h2.start():] if faq_h2 else h + card
    return h1, h, toc, faq

def product_card(lang):
    t = T[lang]
    return f'''<div class="tbcard" id="product">
<img src="/img/hill-olives-1024.webp" width="132" height="96" loading="lazy" alt="" class="tbthumb">
<div><p class="tbh">{t["card_h"]}</p>
<p>{t["card_p"]}</p>
<p class="tbmeta">{t["card_meta"]}</p>
{bokun(lang, "btn bokunButton", t["buy"])}</div>
</div>
'''

# ---------------------------------------------------------------- chrome
CSS = open(os.path.join(ROOT, 'site.css'), encoding='utf-8').read()

def header(lang, slug, menu):
    t = T[lang]; root = path_for(lang, '')
    items = '\n'.join(f'<a href="{path_for(lang, s)}">{html.escape(lbl)}</a>' for s, lbl in menu if s)
    nav = ''.join('<a%s href="%s" hreflang="%s">%s</a>' % (' class="on"' if l == lang else '', path_for(l, slug), l, l.upper()) for l in LANGS)
    return f'''<header class="top"><div class="wrap topbar">
<a class="brand" href="{root}"><img src="/img/logo.webp" width="30" height="30" alt="">{t["brand_a"]}<span>{t["brand_b"]}</span></a>
<div class="navr"><details class="menu"><summary>{t["guides"]} ▾</summary><div class="dropdown">
{items}
<a class="all" href="{root}guides/">{t["all_guides"]} &rarr;</a>
</div></details>
<nav class="lang">{nav}</nav></div>
</div></header>'''

def footer(lang):
    t = T[lang]; root = path_for(lang, '')
    langs = ''.join(f'<a href="{path_for(l, "")}">{LANG_NAME[l]}</a>' for l in LANGS)
    pp = '/privacy-policy.html' if lang == 'en' else f'/{lang}/privacy-policy.html'
    ad = '/affiliate-disclosure.html' if lang == 'en' else f'/{lang}/affiliate-disclosure.html'
    return f'''<footer><div class="wrap"><div class="fcols">
<div><div class="fbrand">{t["brand_a"]}<span>{t["brand_b"]}</span></div><p class="small">A TouringBee project</p></div>
<div><h3>{t["explore"]}</h3><a href="{root}san-gimignano-self-guided-walking-tour/">{t["app"]}</a><a href="{root}guides/">{t["all_guides"]}</a><a href="https://touringbee.com/shop-tbee/" target="_blank" rel="noopener">{t["all_tours"]}</a></div>
<div><h3>{t["legal"]}</h3><a href="{pp}">{t["privacy"]}</a><a href="https://touringbee.com/terms-and-conditions-of-use/" target="_blank" rel="noopener">{t["terms"]}</a><a href="{ad}">{t["disclosure"]}</a></div>
<div><h3>{t["contact"]}</h3><a href="mailto:info@touringbee.com">info@touringbee.com</a><a href="https://www.instagram.com/touringbeeapp" target="_blank" rel="noopener">Instagram</a></div>
<div><h3>{t["languages"]}</h3>{langs}</div>
</div>
<div class="fbottom">© 2026 San Gimignano Guide · TouringBee Limited<div class="small">{t["footer_note"]}</div></div>
</div></footer>'''

BOKUN_JS = """<script>/* Bókun engine: lazy (first interaction or 3 s), never on load; first tap on mobile is caught and replayed */
(function(){var st=0,q=null;function load(){if(st)return;st=1;var s=document.createElement('script');s.async=true;
s.src='https://widgets.bokun.io/assets/javascripts/apps/build/BokunWidgetsLoader.js?bookingChannelUUID=%s';
s.onload=function(){st=2;if(q){var el=q;q=null;setTimeout(function(){el.click();},700);}};document.body.appendChild(s);}
['mouseover','touchstart','scroll','keydown','pointerdown'].forEach(function(e){window.addEventListener(e,load,{once:true,passive:true});});setTimeout(load,3000);
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.bokunButton');if(!a||st===2||a.dataset.tbq)return;
e.preventDefault();a.dataset.tbq='1';q=a;load();setTimeout(function(){if(q===a){q=null;window.location.href=a.href;}},5000);},true);})();</script>""" % CHANNEL

def sticky(lang):
    t = T[lang]
    return f'''<div class="stickybuy" id="stickybuy"><div class="p">{t["sticky_title"]} <small>{t["sticky_sub"]}</small></div>{bokun(lang, "btn bokunButton", t["buy_short"])}</div>
<script>(function(){{var b=document.getElementById('stickybuy');function s(){{b.classList.toggle('show',window.scrollY>700)}}window.addEventListener('scroll',s,{{passive:true}});s();}})();</script>'''

def head(lang, slug, title, desc, jsonld, langs_avail, og_type='article', noindex=False):
    url = BASE + path_for(lang, slug)
    alts = '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, slug)}">' for l in langs_avail)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", slug)}">'
    rob = '<meta name="robots" content="noindex">\n' if noindex else ''
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{rob}<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="San Gimignano Guide">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/img/skyline-1536.webp">
<meta property="og:locale" content="{lang}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/favicon-180.png">
<link rel="preload" as="image" href="/img/skyline-768.webp" media="(max-width:767px)">
<link rel="preload" as="image" href="/img/skyline-1536.webp" media="(min-width:768px)">
<style>{CSS}</style>
<script type="application/ld+json">{jsonld}</script>
</head>
<body>
'''

def jsonld(lang, slug, title, desc, h1, faq, crumbs, is_pillar):
    url = BASE + path_for(lang, slug)
    g = [{"@type": "Article", "@id": url + "#article", "headline": h1, "description": desc, "inLanguage": lang,
          "url": url, "mainEntityOfPage": url, "image": BASE + "/img/skyline-1536.webp",
          "datePublished": TODAY, "dateModified": TODAY,
          "author": {"@type": "Person", "name": "Eugene", "worksFor": {"@type": "Organization", "name": "TouringBee"}},
          "publisher": {"@type": "Organization", "name": "TouringBee", "url": "https://touringbee.com/", "logo": {"@type": "ImageObject", "url": BASE + "/favicon-180.png"}}},
         {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(crumbs)]}]
    if faq:
        g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if is_pillar:
        g.append({"@type": "Product", "name": "San Gimignano self-guided audio walk" if lang == 'en' else "Аудиопрогулка по Сан-Джиминьяно",
                  "description": T[lang]['card_p'], "image": BASE + "/img/hill-olives-1024.webp", "sku": "tuscanyt1",
                  "brand": {"@type": "Brand", "name": "TouringBee"},
                  "offers": {"@type": "Offer", "price": "9.99", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                             "url": url}})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False)

# ---------------------------------------------------------------- pages
def write(rel, s):
    p = os.path.join(PUB, rel.lstrip('/'))
    if p.endswith('/'): p += 'index.html'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)

def build_lang(lang, arts, menu):
    t = T[lang]
    for meta, body, langs_avail in arts:
        slug = meta['slug']; is_pillar = slug == ''
        h1, bodyhtml, toc, faq = transform(body, lang, slug)
        crumbs = [(t['home'], path_for(lang, ''))] + ([] if is_pillar else [(h1, path_for(lang, slug))])
        ld = jsonld(lang, slug, meta['seo_title'], meta['meta'], h1, faq, crumbs, is_pillar)
        out = head(lang, slug, meta['seo_title'], meta['meta'], ld, langs_avail, og_type='website' if is_pillar else 'article')
        out += header(lang, slug, menu) + '\n<main>\n'
        tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
        if is_pillar:
            out += f'''<div class="hero"><div class="wrap">
<h1>{html.escape(h1)}</h1>
<p class="byline">{t["byline"]}</p>
<div class="herocard">{bokun(lang, "btn bokunButton", t["buy"])}
<a class="btn dark" href="https://www.tiqets.com/{"ru" if lang=="ru" else "en"}/san-gimignano-attractions-c104921/tickets-for-san-gimignano-pass-p974610/?partner=touringbee_limited-180893&amp;tq_campaign=sangimignanoguide" target="_blank" rel="noopener sponsored">{t["pass_btn"]}</a></div>
<p class="herometa">{t["card_meta"]}</p>
<audio controls preload="none" src="/audio/tuscanyt1_{lang}_intro.mp3" aria-label="{t["listen"]}"></audio>
</div></div>
'''
        else:
            out += f'''<div class="arthero"><div class="wrap">
<div class="crumbs"><a href="{path_for(lang, "")}">{t["home"]}</a> › {html.escape(h1)}</div>
<h1>{html.escape(h1)}</h1>
<p class="byline">{t["byline"]}</p>
<div class="hbtns">{bokun(lang, "btn bokunButton", t["buy"])}
<a class="btn outline" href="https://www.getyourguide.com/san-gimignano-l527/?partner_id=0M4BUCG&amp;utm_medium=travel_agent" target="_blank" rel="noopener sponsored">{t["trips_btn"]}</a></div>
</div></div>
'''
        out += f'''<div class="wrap prose">
<details class="toc"><summary>{t["toc"]}</summary><ol>{tocs}</ol></details>
{bodyhtml}
<p class="disc">{t["aff_line"]}</p>
</div>
</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
        write(path_for(lang, slug), out)
    # guides index
    items = ''.join(f'<li><a href="{path_for(lang, s)}">{html.escape(l)}</a></li>' for s, l in menu)
    ld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": t['guides_h1'], "url": BASE + path_for(lang, 'guides'), "inLanguage": lang}, ensure_ascii=False)
    out = head(lang, 'guides', t['guides_title'] + ' | TouringBee', t['guides_desc'], ld, LANGS, 'website')
    out += header(lang, 'guides', menu) + f'''<main><div class="arthero"><div class="wrap"><h1>{t["guides_h1"]}</h1><p>{t["guides_desc"]}</p></div></div>
<div class="wrap prose"><ul class="related">{items}</ul>{product_card(lang)}</div></main>{footer(lang)}{BOKUN_JS}</body></html>'''
    write(path_for(lang, 'guides'), out)

def legal_pages():
    for lang in LANGS:
        pre = '' if lang == 'en' else f'/{lang}'
        src = os.path.join(ROOT, 'legal', f'{lang}.json')
        if not os.path.exists(src): src = os.path.join(ROOT, 'legal', 'en.json')
        L = json.load(open(src, encoding='utf-8'))
        for key in ('privacy', 'disclosure'):
            page = L[key]; fn = 'privacy-policy.html' if key == 'privacy' else 'affiliate-disclosure.html'
            url = BASE + f'{pre}/{fn}'
            out = f'''<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page["title"])} | San Gimignano Guide</title><meta name="description" content="{html.escape(page["title"])}"><link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.ico" sizes="any"><style>{CSS}</style></head><body>
{header(lang, "", MENU[lang])}<main><div class="arthero"><div class="wrap"><h1>{html.escape(page["title"])}</h1></div></div><div class="wrap prose">{page["html"]}</div></main>{footer(lang)}</body></html>'''
            write(f'{pre}/{fn}', out)

MENU = {}
MENU_LABEL = {
 'en': {'san-gimignano-self-guided-walking-tour': 'Self-guided walking tour', 'san-gimignano-tickets': 'Tickets & San Gimignano Pass',
        'how-to-visit-san-gimignano': 'How to visit', 'things-to-see-in-san-gimignano': 'What to see',
        'san-gimignano-guided-vs-self-guided-tour': 'Guided vs self-guided', 'best-time-to-visit-san-gimignano': 'Best time to visit',
        'how-to-get-to-san-gimignano': 'How to get there'},
 'ru': {'san-gimignano-self-guided-walking-tour': 'Аудиопрогулка', 'san-gimignano-tickets': 'Билеты и San Gimignano Pass',
        'how-to-visit-san-gimignano': 'Как посетить', 'things-to-see-in-san-gimignano': 'Что посмотреть',
        'san-gimignano-guided-vs-self-guided-tour': 'С гидом или самостоятельно', 'best-time-to-visit-san-gimignano': 'Когда ехать',
        'how-to-get-to-san-gimignano': 'Как добраться'},
}

def main():
    arts_by_lang = {}
    for lang in LANGS:
        arts = []
        for fn in sorted(glob.glob(os.path.join(ROOT, 'content', lang, '*.md'))):
            meta, body = parse(fn)
            arts.append((meta, body))
        arts_by_lang[lang] = arts
    slugs_by_lang = {l: {m['slug'] for m, _ in a} for l, a in arts_by_lang.items()}
    for lang, arts in arts_by_lang.items():
        menu = []
        for meta, body in arts:
            h1 = re.search(r'^# (.+)$', body, re.M).group(1)
            short = meta.get('menu') or h1.split(':')[0] if meta['slug'] else None
            if meta['slug']: menu.append((meta['slug'], MENU_LABEL[lang].get(meta['slug'], h1)))
        MENU[lang] = menu
    for lang, arts in arts_by_lang.items():
        triples = [(m, b, [l for l in LANGS if m['slug'] in slugs_by_lang[l]]) for m, b in arts]
        build_lang(lang, triples, MENU[lang])
    legal_pages()
    # 404
    t = T['en']
    write('/404.html', f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{t["nf_title"]}</title><meta name="robots" content="noindex"><style>{CSS}</style></head><body>{header("en", "", MENU["en"])}<main><div class="wrap prose"><h1>{t["nf_title"]}</h1><p>{t["nf_p"]} <a href="/">San Gimignano Guide</a></p></div></main>{footer("en")}</body></html>''')
    # sitemap
    urls = []
    for lang, arts in arts_by_lang.items():
        for m, _ in arts + [({'slug': 'guides'}, None)]:
            s = m['slug']
            av = [l for l in LANGS if s == 'guides' or s in slugs_by_lang[l]]
            alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, s)}"/>' for l in av)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", s)}"/>'
            urls.append(f'<url><loc>{BASE}{path_for(lang, s)}</loc><lastmod>{TODAY}</lastmod>{alts}</url>')
    write('/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(urls) + '\n</urlset>\n')
    write('/robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
    lines = ['# San Gimignano Guide', '', '> Independent guide to visiting San Gimignano (Tuscany) on your own: tickets and the San Gimignano Pass, timing, getting there, what to see, and the TouringBee self-guided audio walk (15 stops, €9.99, offline, 7 languages).', '']
    for lang in LANGS:
        lines.append(f'## {LANG_NAME[lang]}')
        lines.append(f'- [{T[lang]["home"]}]({BASE}{path_for(lang, "")})')
        for s, l in MENU[lang]: lines.append(f'- [{l}]({BASE}{path_for(lang, s)})')
        lines.append('')
    write('/llms.txt', '\n'.join(lines))
    print('built:', LANGS)

if __name__ == '__main__':
    main()
