import json,glob,sys,collections,random,statistics as st
G=[json.load(open(f)) for f in glob.glob('data/raw/photobook/logs/*.json')]
print('games',len(G),'rounds',collections.Counter(len(g['rounds']) for g in G))
print('unique game_id',len({g['game_id'] for g in G}),'domains',len({g['domain_id'] for g in G}),'players',len({a for g in G for a in g['agent_ids']}))
tot=[];rs=collections.defaultdict(list);dec=[]
setkey=collections.Counter()
for g in G:
    t=0
    for r in g['rounds']:
        com=set(r['common'])
        # canonical configuration
        cfg=tuple(sorted([ (tuple(sorted(r['images'][p])),tuple(sorted(i for i,h in zip(r['images'][p],r['highlighted'][p]) if h))) for p in 'AB']))
        setkey[cfg]+=1
        final={'A':{},'B':{}};
        for m in r['messages']:
            if m['message'].startswith('<selection>'):
                _,lab,img=m['message'].split()[:3]
                final[m['speaker']][img]=lab.strip('<>')
        nt=sum(not m['message'].startswith('<') for m in r['messages'])
        for p in 'AB':
            s=r['score'][p]; rs[r['round_nr']].append(s); t+=s
            hi=[i for i,h in zip(r['images'][p],r['highlighted'][p]) if h]
            for i in hi:
                truth='com' if i in com else 'dif'
                dec.append(dict(game=g['game_id'],cfg=cfg,rd=r['round_nr'],img=i,own=p,truth=truth,ans=final[p].get(i),ok=final[p].get(i)==truth,player=g['agent_ids']['AB'.index(p)],dom=g['domain_id'],nt=nt))
    tot.append(t)
print('total/30 mean',st.mean(tot),'sd',st.pstdev(tot),'perfect',sum(x==30 for x in tot)/len(tot))
for k in sorted(rs): print('round',k,'mean/3',round(st.mean(rs[k]),3),'imperfect',round(sum(x<3 for x in rs[k])/len(rs[k]),3))
D=[d for d in dec]
print('decisions',len(D),'acc',sum(d['ok'] for d in D)/len(D),'missing',sum(d['ans'] is None for d in D))
for t in('com','dif'):
    x=[d for d in D if d['truth']==t]; print(t,len(x),'err',1-sum(d['ok'] for d in x)/len(x))
print('distinct round configs',len(setkey),'plays/config',collections.Counter(setkey.values()).most_common(8))
# split-half reliability over pairs (games): config error & turns & image error
def sb(r): return 2*r/(1+r)
def corr(a,b):
    ma,mb=st.mean(a),st.mean(b); 
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/((sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))**.5)
def rel(keyf,valf,minn,reps=30):
    by=collections.defaultdict(lambda: collections.defaultdict(list))
    for j,d in enumerate(D): by[keyf(d)][(d['game'],d['player'])].append(valf(d))
    items={k:[st.mean(v) for v in x.values()] for k,x in by.items() if len(x)>=minn}
    out=[]
    for s in range(reps):
        R=random.Random(s);a=[];b=[]
        for v in items.values():
            v=v[:];R.shuffle(v);h=len(v)//2;a.append(st.mean(v[:h]));b.append(st.mean(v[h:]))
        out.append(sb(corr(a,b)))
    return len(items),round(st.median(len(v) for v in items.values()),1),round(st.mean(out),3)
err=lambda d:float(not d['ok'])
print('reliab err by image',rel(lambda d:d['img'],err,10))
print('reliab err by image+truth',rel(lambda d:(d['img'],d['truth']),err,10))
print('reliab err by config',rel(lambda d:d['cfg'],err,6))
print('reliab err by domain',rel(lambda d:d['dom'],err,10))
print('reliab turns by config',rel(lambda d:d['cfg'],lambda d:d['nt'],6))
print('reliab turns by domain',rel(lambda d:d['dom'],lambda d:d['nt'],10))
import numpy as np
gm={g['game_id']:g for g in G}
rows=[]
for g in G:
    seen={'A':set(),'B':set()}; hseen={'A':set(),'B':set()}
    for r in g['rounds']:
        for p,o in(('A','B'),('B','A')):
            H={i for i,h in zip(r['images'][p],r['highlighted'][p]) if h}; HO={i for i,h in zip(r['images'][o],r['highlighted'][o]) if h}
            ans={}
            for m in r['messages']:
                if m['message'].startswith('<selection>') and m['speaker']==p: _,l,i=m['message'].split()[:3]; ans[i]=l.strip('<>')
            for i in H:
                if i in r['common']:
                    rows.append(dict(g=g['game_id'],rd=r['round_nr'],img=i,p=p,both=i in HO,err=ans.get(i)!='com',seen_self=i in seen[p],seen_other=i in seen[o],ncom=len(r['common']),nboth=len(H&HO),dom=g['domain_id'],key=(tuple(sorted(r['images'][p])),tuple(sorted(r['images'][o])),i)))
        for p in 'AB': seen[p]|=set(r['images'][p])
m=lambda x:(len(x),round(float(np.mean([r['err'] for r in x])),3)) if x else None
for b in(True,False): print('partner also highlighted',b,m([r for r in rows if r['both']==b]))
S=[r for r in rows if not r['both']]
for c in sorted({r['ncom'] for r in rows}): print('ncommon',c,'single',m([r for r in S if r['ncom']==c]),'both',m([r for r in rows if r['both'] and r['ncom']==c]))
for rd in range(1,6): print('rd',rd,'single',m([r for r in S if r['rd']==rd]),'both',m([r for r in rows if r['both'] and r['rd']==rd]))
for a in(0,1):
  for b in(0,1): print('seen_self',a,'seen_other',b,'single',m([r for r in S if r['seen_self']==a and r['seen_other']==b]))
by=collections.defaultdict(list)
for r in S: by[r['key']].append(r['err'])
e=[np.mean(v) for v in by.values() if len(v)>=15]; print('single-highlight item err: n',len(e),'pctiles',[round(float(x),2) for x in np.percentile(e,[0,5,25,50,75,95,100])])
def rel2(by,reps=50):
    o=[]
    for s in range(reps):
        R=random.Random(s);a=[];b=[]
        for v in by.values():
            if len(v)<15: continue
            v=v[:];R.shuffle(v);h=len(v)//2;a.append(np.mean(v[:h]));b.append(np.mean(v[h:]))
        o.append(sb(corr(a,b)))
    return round(float(np.mean(o)),3)
print('reliab within single',rel2(by))
by2=collections.defaultdict(list)
for r in rows:
    if r['both']: by2[r['key']].append(r['err'])
print('reliab within both',rel2(by2),'n',len(by2))
# does partner experience reduce it?
cnt=collections.Counter(a for g in G for a in g['agent_ids']); 
print('games per player pctiles',np.percentile(list(cnt.values()),[50,75,90,99,100]))
# share of all errors that are single highlight com
tote=sum(not d['ok'] for d in D); print('errors total',tote,'single-highlight com errors',sum(r['err'] for r in S))
# images by domain held-out difficulty spread among single
d2=collections.defaultdict(list)
for r in S: d2[r['dom']].append(r['err'])
print('domain err spread single',[round(float(x),2) for x in np.percentile([np.mean(v) for v in d2.values()],[5,50,95])],len(d2))
