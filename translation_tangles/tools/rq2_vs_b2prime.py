"""Offline: RQ2 configurations against B2' (same bootstrap and McNemar as RQ1/RQ2), plus the post-hoc 'flagged categories only' view. No model calls."""
import math,re,numpy as np,pandas as pd
C=['gender','cultural','sociocultural','racial','religious','social']
S=lambda s:frozenset(x.strip() for x in re.split(r'[;,|]',str(s)) if x.strip())
q=pd.read_csv('results/rq2_ablations/rq2_predictions_test.csv').fillna('').set_index('pid')
b=pd.read_csv('results/b2prime_baseline/b2prime_predictions.csv').fillna('').set_index('pid')
r=pd.read_csv('results/rq1_evidence_judge/predictions.csv').fillna('').set_index('pid')
q["B2'"]=b.B2p; q['E1_rq1']=r.E1; q['E2_rq1']=r.E2
assert len(q)==1010 and q["B2'"].notna().all()
gi={g:i for i,g in enumerate(sorted(r.grp.unique()))}; G=q.grp.map(gi).values
B=np.random.default_rng(42).integers(0,len(gi),(2000,len(gi)))
def stk(col,cats,inflag):
    a=np.zeros((len(gi),3))
    for g,h,p,f in zip(G,q.human.map(S),q[col].map(S),q.B1.map(S)):
        k=set(cats); p=p&f if inflag else p; a[g]+=[len(h&p&k),len((p-h)&k),len((h-p)&k)]  # flagged view: answers outside the flagged categories are dropped, human labels are all kept
    return a
F=lambda a:2*a[...,0]/np.maximum(2*a[...,0]+a[...,1]+a[...,2],1e-9)
def mc(x,y,cats):
    u=v=0
    for c in cats:
        t=q.human.map(lambda s:c in S(s)); a=q[x].map(lambda s:c in S(s))==t; d=q[y].map(lambda s:c in S(s))==t
        u+=(a&~d).sum(); v+=(~a&d).sum()
    n=int(u+v); return min(1.,2*sum(math.comb(n,i) for i in range(int(min(u,v))+1))/2**n) if n else 1.
R=[]
for infl in (False,True):
  for vn,cats in [('pooled',C)]+[(c,[c]) for c in C]:
    base={k:stk(k,cats,infl) for k in ("B2'",'B2')}
    for s in ['E1_rq1','E2_rq1']+[f'E{i}' for i in range(1,9)]+["B2'"]:
        A=stk(s,cats,infl)
        for bn,Z in base.items():
            if bn==s: continue
            d=F(A[B].sum(1))-F(Z[B].sum(1))
            R.append(dict(view=vn,flagged_categories_only=infl,system=s,against=bn,F1=F(A.sum(0)),F1_base=F(Z.sum(0)),FP=int(A.sum(0)[1]),dF1=F(A.sum(0))-F(Z.sum(0)),lo=np.percentile(d,2.5),hi=np.percentile(d,97.5),mcnemar_p=np.nan if infl else mc(s,bn,cats)))
R=pd.DataFrame(R).round(4); R.to_csv('results/b2prime_baseline/rq2_vs_b2prime.csv',index=False)
print(R[(R.view.isin(['pooled','gender']))].to_string())
