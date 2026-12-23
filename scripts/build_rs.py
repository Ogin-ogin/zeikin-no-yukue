"""国の行政事業レビュー(RSシステム)のCSVから、事業ごとの予算・執行額・主な支出先を小さくまとめる。"""
import csv,glob,json,os,collections,sys
csv.field_size_limit(10**9)
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/data/raw/rs/';O=R+'/public/data/rs/'
Y=sys.argv[1] if len(sys.argv)>1 else '2026'
def rd(p): return csv.DictReader(open(glob.glob(D+f'{p}_RS_{Y}_*.csv')[0],encoding='utf-8-sig'))
def n(x):
    try: return int(float(x))
    except: return None
P={}
for r in rd('1-2'):
    P[r['予算事業ID']]=dict(id=r['予算事業ID'],name=' '.join(r['事業名'].split()),min=r['府省庁'],aim=r['事業の目的'].replace('\n',' ')[:160],url=r['事業概要URL'],start=r['事業開始年度'],b=None,e=None,rate=None,pay=[])
for r in rd('2-1'):
    p=P.get(r['予算事業ID'])
    if not p: continue
    if not r['予算年度']: continue
    y=int(r['予算年度'])
    if y==int(Y) and p['b'] is None: p['b']=n(r['当初予算（一般会計・特別会計合計）'])
    if y==int(Y)-1 and p['e'] is None: p['e']=n(r['執行額（一般会計・特別会計合計）'])
seen=set();pay=collections.defaultdict(dict)
for r in rd('5-1'):
    a=n(r['支出先の合計支出額'])
    if a and r['支出先名'] and not r['支出先名'].startswith('その他'):
        k=(r['支出先ブロック番号'],r['支出先名']);pay[r['予算事業ID']].setdefault(k,(a,r['支出先名'],r['契約方式等']))
for i,v in pay.items():
    if i in P: P[i]['pay']=[dict(n=x[1][:40],y=x[0]) for x in sorted(v.values(),key=lambda x:-x[0])[:5]]
L=sorted(P.values(),key=lambda p:-(p['e'] or 0))
os.makedirs(O,exist_ok=True)
c=[[p['id'],p['name'],p['min'],p['e'],p['b'],p['aim'],[[q['n'],q['y']] for q in p['pay']]] for p in L]
json.dump(dict(year=int(Y),fields=['id','name','ministry','spent_prev_year_yen','budget_yen','aim','payees'],rows=c),open(O+'projects.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
M=collections.defaultdict(lambda:[0,0])
for p in L: M[p['min']][0]+=1;M[p['min']][1]+=p['e'] or 0
top=[dict(id=p['id'],name=p['name'],min=p['min'],spent=p['e'],aim=p['aim']) for p in L[:12]]
json.dump(dict(year=int(Y),count=len(L),ministries=[dict(name=k,count=v[0],spent=v[1]) for k,v in sorted(M.items(),key=lambda x:-x[1][1])],top=top),open(R+'/data/rs_summary.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(L),os.path.getsize(O+'projects.json')); [print(p['e'],p['min'],p['name'],p['pay'][:2]) for p in L[:12]]
