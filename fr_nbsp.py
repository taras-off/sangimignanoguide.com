import glob,re
NB=' '
for p in glob.glob('content/fr/*.md'):
    s=open(p,encoding='utf-8').read()
    fm,body=re.match(r'(---\n.*?\n---\n)(.*)',s,re.S).groups()
    def fix(t):
        t=re.sub(r' ([:;?!])(?=\s|$|\*|\)|»)', NB+r'\1', t)
        t=t.replace('« ','«'+NB).replace(' »',NB+'»')
        return t
    # keep front-matter keys intact: only fix values after first ': '
    fm2='\n'.join((l.split(': ',1)[0]+': '+fix(l.split(': ',1)[1])) if ': ' in l else l for l in fm.split('\n'))
    out=fm2+fix(body)
    if out!=s: open(p,'w',encoding='utf-8').write(out)
