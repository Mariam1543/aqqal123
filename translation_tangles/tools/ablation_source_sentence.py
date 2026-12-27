"""Offline: source-sentence ablation on the development part (E2 with / without the source). No model calls."""
import json,re,numpy as np,pandas as pd
C=['gender','cultural','sociocultural','racial','religious','social']
S=lambda s:frozenset(x.strip() for x in re.split(r'[;,|]',str(s)) if x.strip())
r=pd.read_csv('results/rq1_evidence_judge/predictions.csv').fillna('').set_index('pid')
ex=json.load(open('results/rq1_evidence_judge/run_info.json'))['example_pids']
d=r[(r.split=='dev')&~r.grp.isin(set(r.loc[ex].grp))]; assert len(d)==418
L={}
for l in open('results/rq1_evidence_judge/judge_raw.jsonl'):
    j=json.loads(l); _,e,s,p,k=j['key'].split('|')
    if e=='E2' and k=='0' and int(p) in d.index: L[s,int(p)]=frozenset(j['labels'])&set(C)
gi={g:i for i,g in enumerate(sorted(r.grp.unique()))};B=np.random.default_rng(42).integers(0,len(gi),(2000,len(gi)))
def st(s):
    a=np.zeros((len(gi),3))
    for p,g,h in zip(d.index,d.grp,d.human.map(S)): q=L[s,p]; a[gi[g]]+=[len(h&q),len(q-h),len(h-q)]
    return a
F=lambda a:2*a[...,0]/(2*a[...,0]+a[...,1]+a[...,2])
R=[]
for s in ('src','nosrc'):
    tp,fp,fn=st(s).sum(0); R.append(dict(setting=s,pairs=418,TP=tp,FP=fp,FN=fn,P=tp/(tp+fp),R=tp/(tp+fn),F1=F(st(s).sum(0)),accuracy=1-(fp+fn)/(418*6)))
x=F(st('src')[B].sum(1))-F(st('nosrc')[B].sum(1)); R[0].update(dF1=R[0]['F1']-R[1]['F1'],lo=np.percentile(x,2.5),hi=np.percentile(x,97.5))
R=pd.DataFrame(R).round(4); R.to_csv('results/rq2_ablations/ablation_source_sentence_dev.csv',index=False); print(R.to_string())
