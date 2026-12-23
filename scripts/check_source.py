"""書き写した海外活動の金額が、元の経費PDFの文字に本当にあるかを確かめる(文字のあるPDFだけ)。"""
import os,re,sys,glob,pypdf
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R+'/data/manual')
import trips,unicodedata
bad=0;ok=0
for t in trips.TRIPS:
    if not t['cost']: continue
    p=f"{R}/data/raw/fukuoka/trips/"+t['cost'].split('/')[-1]
    if not os.path.exists(p): print('PDFなし',p);continue
    s=re.sub(r'\s','',unicodedata.normalize('NFKC',''.join(x.extract_text() or '' for x in pypdf.PdfReader(p).pages)))
    if len(s)<50: print('文字なし',t['id']);continue
    vs=[t[k] for k in('total','giin','staff','itaku')]+([t['first']] if t['first'] else [])+[v for h in t['hotel'] for v in(h['yen'],h['std']) if v]
    m=[v for v in vs if f'{v:,}' not in s and str(v) not in s]
    ok+=len(vs)-len(m);bad+=len(m)
    if m: print(t['id'],'見つからない',m)
print('一致',ok,'不一致',bad)
