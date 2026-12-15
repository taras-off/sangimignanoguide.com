import os,re,json,glob,sys
PUB='public'; issues=[]
pages=[p for p in glob.glob(PUB+'/**/*.html',recursive=True)]
for p in pages:
    h=open(p,encoding='utf-8').read()
    if 'href="#audio"' in h: issues.append((p,'#audio left'))
    for w in ['ЗАМЕТКИ','PRODUCTION NOTES','Наталья']:
        if w in h: issues.append((p,'note leak '+w))
    ids=set(re.findall(r'id="([^"]+)"',h))
    for a in re.findall(r'href="#([^"]+)"',h):
        if a not in ids: issues.append((p,'anchor #'+a))
    for u in re.findall(r'href="(/[^"#]*)',h):
        f=PUB+u+('index.html' if u.endswith('/') else '')
        if not (os.path.exists(f) or os.path.exists(PUB+u+'.html')): issues.append((p,'link '+u))
    for u in re.findall(r'src="(/[^"]+)"',h):
        if not os.path.exists(PUB+u): issues.append((p,'img '+u))
    for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
        try: json.loads(j)
        except Exception as e: issues.append((p,'jsonld'))
    for a in re.findall(r'<a [^>]*href="https://www\.(tiqets|getyourguide|booking|headout)[^>]*>',h):
        pass
    for tag in re.findall(r'<a [^>]*href="https://(?:www\.)?(?:tiqets|getyourguide|booking|headout)\.[^"]*"[^>]*>',h):
        if 'sponsored' not in tag: issues.append((p,'not sponsored'))
    txt=re.sub(r'<[^>]+>',' ',h)
    for w in re.findall(r'\b\w+\b',txt):
        if re.search('[а-яА-Я]',w) and re.search('[a-zA-Z]',w): issues.append((p,'mixed '+w))
print(len(pages),'pages'); [print(i) for i in issues[:40]]; print(len(issues),'issues')
