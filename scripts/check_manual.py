"""手で書き写した値の検算。内訳の合計・残余・外部の集計(市民オンブズマン)と突き合わせる。"""
import sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(R,'data','manual'))
import trips,seimu
ok=True
for t in trips.TRIPS:
    if t['total']:
        d=t['total']-(t['giin']+t['staff']+t['itaku'])
        if abs(d)>2: ok=False
        if d: print(t['id'],'差(千円, 四捨五入)',d)
print('trips',len(trips.TRIPS),'total(千円)',sum(t['total'] or 0 for t in trips.TRIPS))
EXT={'R6':(514500000,474377340),'R7':(519500000,449603679)}
for y,l in seimu.D.items():
    for n,_,inc,k,tot,rem in l:
        if sum(k)!=tot or not (inc-tot==rem or (rem==0 and tot>inc)): ok=False;print('NG',y,n,'内訳-合計',sum(k)-tot,'残余差',inc-tot-rem)
    inc=sum(x[2] for x in l);sp=sum(x[2]-max(0,x[5]) for x in l)
    print(y,'収入',inc,'収入-残余',sp,'外部集計',EXT.get(y))
sys.exit(0 if ok else 1)
