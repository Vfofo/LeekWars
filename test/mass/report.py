"""Report on a mass test folder: python3 test/mass/report.py <out folder> [only sessions below N]."""
import json,sys
from collections import Counter,defaultdict
d=sys.argv[1]
F=[json.loads(l) for l in open(d+'/fights.jsonl')]
S={s['session']:s for s in map(json.loads,open(d+'/sessions.jsonl'))}
lim=int(sys.argv[2]) if len(sys.argv)>2 else 10**9
F=[f for f in F if f['session']<lim]
n=len(F); w=Counter(f.get('winner') for f in F)
print(d,'fights',n,'A',w[0],'B',w[1],'draw',w[-1],'crash',sum('crash' in f for f in F))
nodmg=sum(1 for f in F if f.get('first_damage_turn') is None); print('fights with no damage at all',nodmg)
print('draws with damage dealt', sum(1 for f in F if f.get('winner')==-1 and f.get('first_damage_turn') is not None))
mir=[f for f in F if S[f['session']]['mirror']]; wm=Counter(f['winner'] for f in mir); print('mirror fights',len(mir),'A',wm[0],'B',wm[1],'draw',wm[-1])
logs=[f for f in F if f.get('logs')]; print('fights with runtime logs',len(logs))
c=Counter()
for f in logs:
  for x in f.get('log_samples',[]):
    if 'too_much_ops' in x: c['too_much_ops']+=1; break
  else: c['other']+=1
print(' ',dict(c))
print('avg turns (decided)', sum(f['turns'] for f in F if f.get('winner',-1)!=-1)/max(1,sum(1 for f in F if f.get('winner',-1)!=-1)))
ops=[max(f['ops'][:2]) for f in F if 'ops' in f]; print('max ops per fight (avg)',sum(ops)/len(ops)/1e6,'M')
pe=sum(f['est'].get('pred',0) for f in F if 'est' in f); re_=sum(f['est'].get('real',0) for f in F if 'est' in f); print('hit estimate pred/real',round(pe),round(re_), round(pe/max(1,re_),3))
# profiles: asymmetric sessions, profile win rate
pw=defaultdict(lambda:[0,0,0])
for f in F:
  s=S[f['session']]
  if s['mirror']: continue
  a,b=s['sides'][0]['profile'],s['sides'][1]['profile']
  if a==b: continue
  for i,p in enumerate((a,b)):
    pw[p][0 if f['winner']==i else (2 if f['winner']==-1 else 1)]+=1
print('profile W/L/D in non-mirror sessions:',{k:v for k,v in sorted(pw.items(),key=lambda kv:-kv[1][0]/max(1,sum(kv[1])))})
