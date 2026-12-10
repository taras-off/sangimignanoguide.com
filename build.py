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
   pc_rating='★ 4.6 App Store', pc_users='TouringBee app · iOS & Android', pc_title='San Gimignano Self-Guided Audio Tour', pc_badge='Instant access',
   pc_price='€9.99', pc_access='· 1 year access, no subscription',
   pc_f=['100% offline — no Wi-Fi or data needed', 'Offline GPS map — you start each story yourself at the spot',
         '15 stops, from Porta San Giovanni to the Rocca fortress', '7 languages: EN, ES, FR, DE, IT, PL, RU', 'Works on iOS & Android',
         'About 1 hour of audio — the visit itself takes longer'],
   pc_buy='Buy the Audio Guide', pc_demo='Listen to Demo', pc_alt='San Gimignano self-guided audio tour in the TouringBee app',
   chips=['GPS map', '100% offline', '7 languages', '15 stops · ~1 h audio', 'iOS & Android'],
   h_rating='★ 4.6 App Store · self-guided audio walk', h_sub='Tickets, timing and how to visit — plus a self-paced audio walk for the town itself.',
   h_inside="See What's Inside", h_preview='Listen to Preview', h_pass='Buy the San Gimignano Pass',
   pv_h='Hear the guide before you go', pv_p='A 30-second sample — the same voice that walks you from Porta San Giovanni to the Rocca.',
   in_h='What Is This Tour?', in_p='A self-guided audio tour you play on your phone as you walk. An offline GPS map shows where you are, and you start each story yourself when you reach the spot — so you keep your eyes on the towers, not on a screen. Buy once, use offline, keep it for a year.',
   d_h="What You'll Discover on the Walk", d_p='A few of the places and stories on the route — the full walk unfolds in the guide as you go.',
   d=[('walls-gate-800.webp','San Giovanni Gate','Where pilgrims on the road to Rome came through the walls.'),
      ('arch-lane-800.webp','Saffron and the merchants','The spice trade that paid for a skyline of towers.'),
      ('piazza-wide-800.webp','Palazzo Comunale & Torre Grossa','The town hall that built the tallest tower — and then set the limit.'),
      ('piazza-duomo-towers-1024.webp','The Salvucci towers','Two towers, one family, and the rivalry behind them.'),
      ('vineyard-towers-800.webp','The vineyards','Vernaccia, the wine that became Italy\'s first DOC, grows right below the walls.'),
      ('skyline-768.webp','Rocca di Montestaffoli','The old fortress where the walk ends, with the towers in front of you.')],
   how_h='How the Audio Tour Works', how=[('Buy the guide','One payment, instant access. No subscription.'),('Download the app','Get the TouringBee app on iOS or Android and download the tour on Wi-Fi.'),('Start at the gate','Open the guide at Porta San Giovanni, follow the offline map and start each story yourself.'),('Pause & resume','Go at your own pace, stop for the Duomo or the tower, and pick up where you left off.')],
   how_btn='Get the Audio Guide',
   pa_h='Book Tickets & Guided Tours', pa_p='Want to go inside, or prefer a live guide? These are the partners we use.',
   pa=[('Tiqets','San Gimignano Pass','Duomo, Torre Grossa and civic museums · mobile ticket','https://www.tiqets.com/en/san-gimignano-attractions-c104921/tickets-for-san-gimignano-pass-p974610/?partner=touringbee_limited-180893&amp;tq_campaign=sangimignanoguide','piazza-wide-800.webp','Book on Tiqets →'),
       ('GetYourGuide','Guided tours & day trips','Walking tours, wine tastings, trips from Florence and Siena','https://www.getyourguide.com/san-gimignano-l527/?partner_id=0M4BUCG&amp;utm_medium=travel_agent','vineyard-towers-800.webp','Book on GetYourGuide →'),
       ('Booking.com','Hotels in San Gimignano','Stay inside the walls or in the vineyards','https://www.booking.com/searchresults.html?ss=San+Gimignano&amp;aid=1437498','hill-olives-1024.webp','See hotels →')],
   mt_h='More Audio Tours in Tuscany', mt=[('Florence','Self-guided city walk · offline','https://touringbee.com/product/florence-city-tour/'),('Pisa','Self-guided city walk · offline','https://touringbee.com/product/pisa-city-tour/')], mt_btn='View tour →',
   au_h='About the Author', au_p=['This guide is written by <strong>Eugene</strong>, founder of TouringBee and of the travel-content network paris10.travel. He worked as a tour guide before building TouringBee\'s self-guided audio tours, including the San Gimignano walk.','Every price, opening hour and timetable on this site is checked against the official museum, cathedral and town websites, with the season it was verified for. The aim is to leave you more confident and better prepared — and, if you want the full story on the spot, to walk it with you through the app.'],
   fi_h='Walk San Gimignano With Every Story in Your Ears', fi_p='The towers, the families who built them, and the stories you will not read on the signs.', fi_btn='Get the Audio Tour — €9.99',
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
   pc_rating='★ 4,6 в App Store', pc_users='Приложение TouringBee · iOS и Android', pc_title='Аудиогид по Сан-Джиминьяно', pc_badge='Мгновенный доступ',
   pc_price='€9,99', pc_access='· доступ на год, без подписки',
   pc_f=['100% офлайн — без Wi-Fi и мобильного интернета', 'Офлайн-карта с GPS — каждый рассказ вы включаете сами на месте',
         '15 точек от ворот Порта-Сан-Джованни до крепости Рокка', 'Есть на русском и ещё 6 языках', 'Работает на iOS и Android',
         'Около часа аудио — сам визит занимает больше'],
   pc_buy='Купить аудиогид', pc_demo='Послушать фрагмент', pc_alt='Аудиогид по Сан-Джиминьяно в приложении TouringBee',
   chips=['GPS-карта', '100% офлайн', 'На русском', '15 точек · ~1 ч аудио', 'iOS и Android'],
   h_rating='★ 4,6 в App Store · аудиопрогулка в своём темпе', h_sub='Билеты, когда ехать и как всё успеть — плюс аудиопрогулка по самому городу.',
   h_inside='Что внутри', h_preview='Послушать фрагмент', h_pass='Купить San Gimignano Pass',
   pv_h='Послушайте гид до поездки', pv_p='30 секунд — тот же голос, что проведёт вас от Порта-Сан-Джованни до Рокки.',
   in_h='Что это за прогулка?', in_p='Самостоятельная аудиоэкскурсия в телефоне. Офлайн-карта с GPS показывает, где вы, а каждый рассказ вы включаете сами, когда дошли до места, — так что смотрите на башни, а не в экран. Платите один раз, слушаете офлайн, доступ на год.',
   d_h='Что вы увидите на прогулке', d_p='Несколько мест и историй с маршрута — целиком он раскрывается в гиде по ходу прогулки.',
   d=[('walls-gate-800.webp','Ворота Сан-Джованни','Здесь в город входили паломники по дороге в Рим.'),
      ('arch-lane-800.webp','Шафран и купцы','Торговля пряностью, которая оплатила целый лес башен.'),
      ('piazza-wide-800.webp','Палаццо Комунале и Торре-Гросса','Ратуша, построившая самую высокую башню — и установившая предел.'),
      ('piazza-duomo-towers-1024.webp','Башни Сальвуччи','Две башни, одна семья и соперничество за ними.'),
      ('vineyard-towers-800.webp','Виноградники','Верначча, первое вино Италии со статусом DOC, растёт прямо под стенами.'),
      ('skyline-768.webp','Рокка-ди-Монтестаффоли','Старая крепость, где заканчивается прогулка, — и башни перед вами.')],
   how_h='Как работает аудиогид', how=[('Купите гид','Один платёж, доступ сразу. Без подписки.'),('Скачайте приложение','Установите TouringBee на iOS или Android и загрузите тур по Wi-Fi.'),('Начните у ворот','Откройте гид у Порта-Сан-Джованни, идите по офлайн-карте и включайте рассказы сами.'),('Пауза в любой момент','Свой темп: зайдите в собор или на башню и продолжайте с того же места.')],
   how_btn='Купить аудиогид',
   pa_h='Билеты и экскурсии', pa_p='Хотите зайти внутрь или предпочитаете живого гида? Вот партнёры, которыми мы пользуемся сами.',
   pa=[('Tiqets','San Gimignano Pass','Собор, Торре-Гросса и городские музеи · билет в телефоне','https://www.tiqets.com/ru/san-gimignano-attractions-c104921/tickets-for-san-gimignano-pass-p974610/?partner=touringbee_limited-180893&amp;tq_campaign=sangimignanoguide','piazza-wide-800.webp','Купить на Tiqets →'),
       ('GetYourGuide','Экскурсии и поездки','Пешие экскурсии, дегустации, поездки из Флоренции и Сиены','https://www.getyourguide.com/san-gimignano-l527/?partner_id=0M4BUCG&amp;utm_medium=travel_agent','vineyard-towers-800.webp','Смотреть на GetYourGuide →'),
       ('Booking.com','Отели в Сан-Джиминьяно','Внутри стен или среди виноградников','https://www.booking.com/searchresults.ru.html?ss=San+Gimignano&amp;aid=1437498','hill-olives-1024.webp','Смотреть отели →')],
   mt_h='Другие аудиогиды по Тоскане', mt=[('Флоренция','Пешая аудиопрогулка · офлайн','https://touringbee.com/ru/product/progulka-po-florencii/'),('Пиза','Пешая аудиопрогулка · офлайн','https://touringbee.com/ru/product/peshehodnaya-ekskursiya-po-pize-toskana/')], mt_btn='Подробнее →',
   au_h='Об авторе', au_p=['Путеводитель написал <strong>Евгений</strong> — основатель TouringBee и сети туристических сайтов paris10.travel. До того как создать аудиогиды TouringBee, в том числе прогулку по Сан-Джиминьяно, он работал гидом.','Все цены, часы работы и расписания на сайте сверены с официальными сайтами музеев, собора и города, с указанием сезона проверки. Задача простая: чтобы вы чувствовали себя увереннее и были лучше готовы к поездке — а если захотите всю историю на месте, прошли её вместе с приложением.'],
   fi_h='Пройдите Сан-Джиминьяно с историями в наушниках', fi_p='Башни, семьи, которые их строили, и истории, которых нет на табличках.', fi_btn='Купить аудиогид — €9,99',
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
    if slug:   # articles: the audio-guide block right after the introduction
        first = re.search(r'<h2 id=', h)
        if first: h = h[:first.start()] + product_block(lang) + h[first.start():]
    return h1, h, toc, faq

ICON = {
 'off': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 2l20 20"/><path d="M5 12.5a11 11 0 0 1 14 0"/><path d="M8.5 16a6 6 0 0 1 7 0"/><circle cx="12" cy="19.5" r="1"/></svg>',
 'pin': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>',
 'route': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7"/></svg>',
 'globe': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg>',
 'phone': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="7" y="3" width="10" height="18" rx="2"/><line x1="11" y1="18" x2="13" y2="18"/></svg>',
 'clock': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
}
FEAT_ICONS = ['off', 'pin', 'route', 'globe', 'phone', 'clock']
CHIP_ICONS = ['pin', 'off', 'globe', 'clock', 'phone']

def product_block(lang, uid='pc'):
    t = T[lang]
    feats = ''.join(f'<li>{ICON[i]} {f}</li>' for i, f in zip(FEAT_ICONS, t['pc_f']))
    return f'''<div class="product-card" id="product">
<img class="pc-img" width="1024" height="676" loading="lazy" decoding="async" src="/img/product-app-1024.webp" alt="{t["pc_alt"]}">
<div class="pc-body">
<div class="pc-rating"><b>{t["pc_rating"]}</b> · {t["pc_users"]}</div>
<h3>{t["pc_title"]}<span class="badge">{t["pc_badge"]}</span></h3>
<div class="pc-price">{t["pc_price"]} <small>{t["pc_access"]}</small></div>
<ul class="features">{feats}</ul>
<div class="pc-btns">{bokun(lang, "btn bokunButton", t["pc_buy"])}<button type="button" class="btn outline" onclick="var a=document.getElementById('{uid}-audio');a.paused?a.play():a.pause();">{t["pc_demo"]}</button></div>
<audio id="{uid}-audio" preload="none" src="/audio/tuscanyt1_{lang}_intro.mp3"></audio>
</div></div>
'''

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
    pp = '/privacy-policy' if lang == 'en' else f'/{lang}/privacy-policy'
    ad = '/affiliate-disclosure' if lang == 'en' else f'/{lang}/affiliate-disclosure'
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
def landing(lang, bodyhtml, toc):
    t = T[lang]
    pass_url = t['pa'][0][3]
    chips = ''.join(f'<div>{ICON[i]} {c}</div>' for i, c in zip(CHIP_ICONS, t['chips']))
    # drop the body's own product section (the landing has the full product block) and split at FAQ
    bodyhtml = re.sub(r'<h2 id="[^"]*">(The TouringBee San Gimignano audio walk|Аудиопрогулка TouringBee по Сан-Джиминьяно)</h2>.*?(?=<h2 )', '', bodyhtml, flags=re.S)
    m = re.search(r'<h2 id="[^"]+">(FAQ|Вопросы и ответы)</h2>', bodyhtml)
    main_part, tail = (bodyhtml[:m.start()], bodyhtml[m.start():]) if m else (bodyhtml, '')
    tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc if 'TouringBee' not in x)
    disc = ''.join(f'<div class="stop"><img width="800" height="533" loading="lazy" decoding="async" src="/img/{img}" alt="{html.escape(h)}"><div class="s-body"><h3>{h}</h3><p>{p}</p></div></div>' for img, h, p in t['d'])
    steps = ''.join(f'<div class="step"><h3>{a}</h3><p>{b}</p></div>' for a, b in t['how'])
    partners = ''.join(f'<div class="partner"><img width="800" height="533" loading="lazy" src="/img/{img}" alt=""><div class="p-body"><div class="plabel">{lab}</div><h3>{h}</h3><div class="meta">{meta}</div><a class="btn" href="{u}" target="_blank" rel="noopener sponsored">{btn}</a></div></div>' for lab, h, meta, u, img, btn in t['pa'])
    tours = ''.join(f'<div class="tour"><h3>{n}</h3><div class="meta">{m_}</div><a href="{u}?wpam_id=40&amp;utm_source=sangimignanoguide&amp;utm_medium=referral&amp;utm_campaign=crosssell&amp;utm_content={n.lower()}" target="_blank" rel="noopener">{t["mt_btn"]}</a></div>' for n, m_, u in t['mt'])
    au = ''.join(f'<p>{p}</p>' for p in t['au_p'])
    return f'''<div class="hero"><div class="wrap">
<div class="rating">{t["h_rating"]}</div>
<h1>{html.escape(H1_CACHE[lang])}</h1>
<p class="hsub">{t["h_sub"]}</p>
<div class="hbtns2">
<a class="btn dark" href="#inside">{t["h_inside"]}</a>
{bokun(lang, "btn bokunButton", t["pc_buy"])}
<a class="btn ghost" href="#preview" onclick="var a=document.getElementById('pv-audio');if(a){{a.play();}}">{t["h_preview"]}</a>
<a class="btn dark" href="{pass_url}" target="_blank" rel="noopener sponsored">{t["h_pass"]}</a>
</div></div></div>
<div id="preview" class="preview"><h2>{t["pv_h"]}</h2><p>{t["pv_p"]}</p><audio id="pv-audio" controls preload="none" src="/audio/tuscanyt1_{lang}_intro.mp3"></audio></div>
<section id="inside" class="land"><div class="wrap center">
<h2>{t["in_h"]}</h2>
<p class="lead">{t["in_p"]}</p>
<div class="hl">{chips}</div>
{product_block(lang, "home")}
</div></section>
<section class="land"><div class="wrap prose">
<details class="toc"><summary>{t["toc"]}</summary><ol>{tocs}</ol></details>
{main_part}
</div></section>
<section class="land alt"><div class="wrap">
<h2>{t["d_h"]}</h2><p>{t["d_p"]}</p>
<div class="grid">{disc}</div>
</div></section>
<section id="how" class="land"><div class="wrap">
<h2>{t["how_h"]}</h2>
<div class="steps">{steps}</div>
<p class="center" style="margin-top:22px">{bokun(lang, "btn bokunButton", t["how_btn"])}</p>
</div></section>
<section class="land alt"><div class="wrap">
<h2>{t["pa_h"]}</h2><p>{t["pa_p"]}</p>
<p class="disc">{t["aff_line"]}</p>
<div class="partners">{partners}</div>
</div></section>
<section class="land"><div class="wrap">
<h2>{t["mt_h"]}</h2>
<div class="tours">{tours}</div>
</div></section>
<section class="land"><div class="wrap prose">
{tail}
</div></section>
<section class="land"><div class="wrap prose">
<h2>{t["au_h"]}</h2>
<div class="authorbox"><img src="/img/author-eugene.webp" width="104" height="104" loading="lazy" alt="Eugene"><div>{au}</div></div>
</div></section>
<section class="final"><div class="wrap">
<h2>{t["fi_h"]}</h2><p>{t["fi_p"]}</p>
{bokun(lang, "btn bokunButton", t["fi_btn"])}
</div></section>
'''

H1_CACHE = {}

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
        if is_pillar: H1_CACHE[lang] = h1
        crumbs = [(t['home'], path_for(lang, ''))] + ([] if is_pillar else [(h1, path_for(lang, slug))])
        ld = jsonld(lang, slug, meta['seo_title'], meta['meta'], h1, faq, crumbs, is_pillar)
        out = head(lang, slug, meta['seo_title'], meta['meta'], ld, langs_avail, og_type='website' if is_pillar else 'article')
        out += header(lang, slug, menu) + '\n<main>\n'
        tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
        if is_pillar:
            out += landing(lang, bodyhtml, toc)
            out += f'''</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
            write(path_for(lang, slug), out)
            continue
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
<div class="wrap prose"><ul class="related">{items}</ul>{product_block(lang)}</div></main>{footer(lang)}{BOKUN_JS}</body></html>'''
    write(path_for(lang, 'guides'), out)

def legal_pages():
    for lang in LANGS:
        pre = '' if lang == 'en' else f'/{lang}'
        src = os.path.join(ROOT, 'legal', f'{lang}.json')
        if not os.path.exists(src): src = os.path.join(ROOT, 'legal', 'en.json')
        L = json.load(open(src, encoding='utf-8'))
        for key in ('privacy', 'disclosure'):
            page = L[key]; fn = 'privacy-policy.html' if key == 'privacy' else 'affiliate-disclosure.html'
            url = BASE + f'{pre}/{fn[:-5]}'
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
