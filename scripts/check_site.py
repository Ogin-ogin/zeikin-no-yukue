"""docs/ の点検: 内部リンク切れ、id、個人情報らしき文字列、金額の一致。"""
import os,re,sys,json,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));O=R+'/docs';bad=[];ids={}
F=[os.path.join(d,f) for d,_,fs in os.walk(O) for f in fs if f.endswith('.html')]
T={p:open(p,encoding='utf-8').read() for p in F}
for p,s in T.items(): ids[os.path.normpath(p)]=set(re.findall(r'\bid="([^"]+)"',s))
ext=set()
for p,s in T.items():
    for u in re.findall(r'(?:href|src)="([^"]+)"',s):
        u=html.unescape(u)
        if u.startswith('http'): ext.add(u);continue
        a,_,h=u.partition('#');a=a.split('?')[0];q=os.path.normpath(os.path.join(os.path.dirname(p),a)) if a else os.path.normpath(p)
        if not os.path.exists(q): bad.append((p,u))
        elif h and q.endswith('.html') and h not in ids[q]: bad.append((p,u,'id'))
    if '{r}' in s or '{e(' in s or '{REPO}' in s or '{BASE}' in s: bad.append((p,'置換もれ'))
    if re.search(r'@(?:icloud|gmail)|090-|080-',s): bad.append((p,'個人情報の疑い'))
    for g in re.findall(r'og:image" content="[^"]*/img/([^"]+)"',s):
        if not os.path.exists(f'{O}/img/{g}'): bad.append((p,g))
for t in json.load(open(R+'/data/trips.json',encoding='utf-8')):
    s=T[os.path.join(O,'kaigai',t['id']+'.html')] if os.path.join(O,'kaigai',t['id']+'.html') in T else next(v for k,v in T.items() if k.endswith(t['id']+'.html'))
    if t['total'] and f"{t['total']*1000:,}円" not in s: bad.append((t['id'],'金額'))
    for h in t['hotel']:
        if h['yen'] and f"{h['yen']:,}円" not in s: bad.append((t['id'],h))
print('pages',len(F),'external',len(ext),'bad',len(bad));print(*bad[:20],sep='\n')
if '--ext' in sys.argv: print(*sorted(ext),sep='\n')
sys.exit(bool(bad))
