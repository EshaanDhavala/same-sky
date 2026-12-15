import json,collections,numpy as np,random
T=json.load(open('data/raw/onecommon/final_transcripts.json')); S={}
import copy
def fix(s):
    s=copy.deepcopy(s)
    for v in s['kbs']:
        for d in v:
            if isinstance(d['color'],str): d['color']=int(d['color'][4:].split(',')[0])
    return s
for f in('aaai_train_scenarios.json','aaai_train_scenarios_2.json'):
    for s in json.load(open('data/raw/onecommon/'+f)): S[s['uuid']]=s
print('dialogues',len(T),'scenarios',len(S)); 
Y=[];X=[];sh=[];scen=[]
from itertools import product
def feats(s):
    s=fix(s);k=s['kbs']; a,b=k; ida={d['id']:d for d in a}; idb={d['id']:d for d in b}; common=set(ida)&set(idb)
    out=[]
    n=len(common)
    # distinctiveness of shared dots in size/colour within each view
    def dist(v,i): 
        return min(((v[i]['size']-d['size'])/4)**2+((v[i]['color']-d['color'])/75)**2 for j,d in v.items() if j!=i)**.5
    da=[dist(ida,i) for i in common]; db=[dist(idb,i) for i in common]; mn=[min(x,y) for x,y in zip(da,db)]
    col=[abs(ida[i]['color']-128) for i in common]; sz=[abs(ida[i]['size']-10) for i in common]
    ua=[dist(ida,i) for i in ida if i not in common]
    return [n,max(mn),np.mean(mn),max(col),max(sz),max(ua) if ua else 0,np.mean([d['color'] for d in a])]
miss=0
for t in T:
    s=S.get(t['scenario_uuid']) 
    if not s or t.get('outcome') is None and 'outcome' not in t: miss+=1; continue
    X.append(feats(s));Y.append(int(t['outcome']['reward'] if isinstance(t['outcome'],dict) else t['outcome']));scen.append(t['scenario_uuid']);sh.append(X[-1][0])
X=np.array(X,float);Y=(np.array(Y)==1).astype(int);print('used',len(Y),'miss',miss,'success',Y.mean());sh=np.array(sh)
for k in sorted(set(sh)): print('shared',k,(sh==k).sum(),round(Y[sh==k].mean(),3))
print('plays per scenario',collections.Counter(collections.Counter(scen).values()))
def auc(y,p):
    r=np.argsort(np.argsort(p))+1; n1=y.sum(); return (r[y==1].sum()-n1*(n1+1)/2)/(n1*(len(y)-n1))
try:
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    from sklearn.linear_model import LogisticRegression as L
    from sklearn.pipeline import make_pipeline as mp
    from sklearn.preprocessing import StandardScaler as SS
    from sklearn.model_selection import cross_val_predict as c,GroupKFold
    cv=GroupKFold(5); gr=np.array(scen)
    for n,m,XX in(('shared only',mp(SS(),L()),X[:,:1]),('logit',mp(SS(),L()),X),('gbm',H(max_depth=3,learning_rate=.05,max_iter=150),X)):
        p=c(m,XX,Y,cv=cv,groups=gr,method='predict_proba')[:,1]; print(n,'AUC',round(auc(Y,p),3),'decile success',[round(Y[np.argsort(p)[i::1][:0]].mean(),2) if 0 else round(Y[q].mean(),2) for q in np.array_split(np.argsort(p),10)])
        for k in (4,5,6):
            if n!='shared only': print('   within shared',k,round(auc(Y[sh==k],p[sh==k]),3))
except ImportError as e: print(e)
