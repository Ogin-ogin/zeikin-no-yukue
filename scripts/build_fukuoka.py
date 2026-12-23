"""福岡県議会の公開ページ(data/raw/fukuoka)と書き写した値(data/manual)から data/*.json を作る。"""
import sys,os,re,json,glob,unicodedata,warnings
from bs4 import BeautifulSoup
warnings.filterwarnings('ignore')
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(R,'data','manual'))
import trips,seimu
F=os.path.join(R,'data','raw','fukuoka');G='https://www.gikai.pref.fukuoka.lg.jp'
def soup(p): return BeautifulSoup(open(p,encoding='utf-8',errors='replace').read(),'lxml')
def norm(s):
    s=unicodedata.normalize('NFKC',s)
    s=re.sub(r'[\s\u200b\ufeff]+','',s)
    for a,b in {'德':'徳','𠮷':'吉','藏':'蔵','髙':'高','﨑':'崎','氣':'気','濵':'浜','邊':'辺','邉':'辺','寬':'寛','凛':'凜'}.items(): s=s.replace(a,b)
    return s
def dump(n,o):
    p=os.path.join(R,'data',n)
    with open(p,'w',encoding='utf-8',newline='\n') as f: json.dump(o,f,ensure_ascii=False,indent=1);f.write('\n')
    print(n,len(o) if hasattr(o,'__len__') else '')
# --- 名簿
mem=[];s=open(F+'/pages/site_giin_all.html',encoding='utf-8').read()
for a in BeautifulSoup(s,'lxml').find_all('a',href=re.compile(r'^/site/giin/[a-z]+-[a-z]+\.html$')):
    t=a.get_text(' ',strip=True);m=re.match(r'(.+?)\s*[（(](.+?)[)）]',t)
    tr=a.find_parent('tr')
    if not m or not tr: continue
    slug=a['href'].split('/')[-1][:-5]
    if any(x['id']==slug for x in mem): continue
    d={}
    for r in soup(f'{F}/giin/{slug}.html').find_all('tr'):
        c=[x.get_text('\n',strip=True) for x in r.find_all(['th','td'])]
        if len(c)>=2: d[re.sub(r'\s','',c[-2])]=c[-1]
    name=re.sub(r'\s+',' ',m.group(1)).strip()
    mem.append(dict(id=slug,name=name,kana=re.sub(r'\s+',' ',m.group(2)).strip(),group=re.sub(r'\s','',tr.find_all('td')[-1].get_text()),
      district=re.sub(r'\s','',d.get('選挙区','')),terms=int((re.search(r'\d+',unicodedata.normalize('NFKC',d.get('当選回数','0'))) or [0])[0]),
      posts=[x.strip(' 　\u200b') for x in d.get('所属委員会等','').split('\n') if x.strip(' 　\u200b')],url=G+a['href']))
idx={norm(m['name']):m['id'] for m in mem}
# --- 質問
Q=[]
for p in sorted(glob.glob(F+'/q/*-*.html')):
    k,t=os.path.basename(p)[:-5].split('-')
    if k=='saiketsu': continue
    y=2018+int(t[:2]);sp=soup(p)
    for tr in sp.find_all('tr'):
        c=tr.find_all(['td','th']);tx=[x.get_text('\n',strip=True) for x in c]
        di=next((i for i,x in enumerate(tx) if re.fullmatch(r'\d+\s*月\s*\d+\s*日.*',unicodedata.normalize('NFKC',x).replace('\n',''))),None)
        if di is None or len(tx)<di+4: continue
        mo,da=map(int,re.findall(r'\d+',unicodedata.normalize('NFKC',tx[di]))[:2])
        body='\n'.join(x.get_text('\n',strip=True) for x in c[di+3:di+4])
        items=[re.sub(r'\s+',' ',x).strip(' 　\u200b') for x in re.split(r'(?:^|\n)[\s\u200b]*一[、，]\s*',body)]
        items=[x for x in items if x and 'その他県政一般' not in x]
        Q.append(dict(date=f'{y}-{mo:02d}-{da:02d}',kind='代表質問' if k=='daihyou' else '一般質問',name=re.sub(r'[\s\u200b]','',tx[di+2]),group=re.sub(r'\s','',tx[di+1]),items=items,url=f'{G}/site/honkaigi/{k}-{t}.html'))
# 手元に無い月の分は、前に作ったJSONの内容を残す
old=os.path.join(R,'data','questions.json')
if os.path.exists(old):
    have={q['url'] for q in Q};Q+=[q for q in json.load(open(old,encoding='utf-8')) if q['url'] not in have]
miss={}
for q in Q:
    q['member']=idx.get(norm(q['name']))
    if not q['member']: miss[q['name']]=miss.get(q['name'],0)+1
print('質問',len(Q),'名簿に無い名前',miss)
Q.sort(key=lambda q:q['date'],reverse=True)
# --- 海外活動
T=[]
for t in trips.TRIPS:
    t=dict(t);t['named']=[dict(name=n,member=idx.get(norm(n))) for n in t['named']]
    T.append(t)
print('名簿に無い参加者',sorted({n['name'] for t in T for n in t['named'] if not n['member']}))
S=[]
for y,l in seimu.D.items():
    for n,doc,inc,k,tot,rem in l: S.append(dict(year=y,label=seimu.LABEL[y],group=n,income=inc,items=dict(zip(seimu.K,k)),total=tot,rest=inc-tot,url=f'{G}/uploaded/pdf/{doc}.pdf' if str(doc).startswith('r3-') else f'{G}/uploaded/attachment/{doc}.pdf'))
dump('members.json',mem);dump('questions.json',Q);dump('trips.json',T);dump('seimu.json',S)
