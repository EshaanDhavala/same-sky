import json,random,time,urllib.request,re
T=json.load(open('data/raw/onecommon/final_transcripts.json'));random.Random(1).shuffle(T)
def ask(msgs):
    b=json.dumps(dict(model='llama3.2',messages=msgs,stream=False,format='json',options=dict(temperature=.7,num_predict=120))).encode()
    r=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:11434/api/chat',b,{'Content-Type':'application/json'}),timeout=120))
    return r['message']['content'],r.get('eval_count',0),r.get('eval_duration',1),r.get('prompt_eval_count',0)
def view(kb): 
    out=[]
    for i,d in enumerate(kb):
        c=int(d['color'][4:].split(',')[0]) if isinstance(d['color'],str) else d['color']
        out.append(f"dot {i+1}: x={d['x']-215:+d}, y={215-d['y']:+d}, size={d['size']}, darkness={round((255-c)/255,2)}")
    return '\n'.join(out)
wins=0;n=0;bad=0;t0=time.time();tok=dur=0
for t in T[:12]:
    kb=t['scenario']['kbs'];H=[];pick=[None,None]
    sysm=[f"""Two players each see a circle containing 7 dots. Views are shifted, so only some dots are shared. Coordinates differ between players; never mention raw coordinates or dot numbers. Chat to find ONE dot you both see, then both select it.
Your dots:\n{view(k)}\nReply in JSON: {{"message": "short chat message"}} to talk, or {{"select": dot_number}} once you both agreed.""" for k in kb]
    for turn in range(12):
        p=turn%2
        if pick[p] is not None: continue
        m=[{'role':'system','content':sysm[p]}]+[{'role':'assistant' if a==p else 'user','content':x} for a,x in H]
        if len(m)==1: m.append({'role':'user','content':'You start.'})
        if turn>=8: m.append({'role':'user','content':'Select now: {"select": dot_number}'})
        o,a,b,_=ask(m);tok+=a;dur+=b
        try: j=json.loads(o)
        except Exception: bad+=1; continue
        if j.get('select') not in (None,'') :
            try: pick[p]=kb[p][int(j['select'])-1]['id'];H.append((p,'(I selected a dot.)'))
            except Exception: bad+=1
        elif j.get('message'): H.append((p,str(j['message'])))
        else: bad+=1
        if None not in pick: break
    n+=1; w=pick[0] is not None and pick[0]==pick[1]; wins+=w
    if n<=2: print('human',t['outcome'],'AI',w,pick); [print('  ',a,x[:150]) for a,x in H]
print('games',n,'wins',wins,'bad',bad,'sec/game',round((time.time()-t0)/n,1),'tok/s',round(tok/(dur/1e9),1))
