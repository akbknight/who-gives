"""Government grants in the returns of the same charities: 2024 to 2025, held against 2023 to 2024.
A charity counts when it reported at least $100,000 from governments (federal, state, local or foreign) in the first of the two years and filed both, each for a whole year."""
import json, os, sys, numpy as np, pandas as pd
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,f'{ROOT}/code'); from where import CAUSE, WORDS; RAW=f'{ROOT}/raw'
C=['ein','end','TaxPeriodBeginDt','TaxPeriodEndDt','TotalContributionsAmt','GovernmentGrantsAmt']
d=pd.concat([pd.read_csv(f'{RAW}/{f}_lines.tsv.gz',sep='\t',dtype={'ein':str,'end':str},usecols=C) for f in ('pairs','years')]).drop_duplicates(['ein','end'],keep='first')
for c in C[4:]: d[c]=pd.to_numeric(d[c],errors='coerce').fillna(0)
d['days']=(pd.to_datetime(d.TaxPeriodEndDt,errors='coerce')-pd.to_datetime(d.TaxPeriodBeginDt,errors='coerce')).dt.days; d=d[d.days.between(350,380)].copy(); d['y']=d.end.str[:4].astype(int); d['m']=d.end.str[5:]
B=pd.read_pickle(f'{RAW}/bmf.pkl').drop_duplicates('EIN').set_index('EIN'); byn={c:a for a,cs in CAUSE for c in cs}; st=pd.read_pickle(f'{RAW}/lake990.pkl').sort_values('end').drop_duplicates('EIN',keep='last').set_index('EIN').TaxStatus; d=d[d.ein.map(st)=='501c3']
# The climate fund of the Environmental Protection Agency gave these eight billions and then tried to take it back. They'd drown everybody else.
CLIMATE=['900868299','922069788','205189202','112421972','932705500','931360335','462815132','473526004']; d=d[~d.ein.isin(CLIMATE)]
d['g']=d.GovernmentGrantsAmt; d['o']=d.TotalContributionsAmt-d.GovernmentGrantsAmt; nm=d.ein.map(B.NAME).fillna(''); word={t:next((a for a,p in WORDS if p.search(t)),'unknown') for t in nm.unique()}; d['cause']=d.ein.map(B.NTEE_CD).str[:1].map(byn).fillna(nm.map(word)); d['state']=d.ein.map(B.STATE).fillna('')
K=['ein','m']; P={y:d[d.y==y].drop_duplicates(K,keep='last').set_index(K) for y in (2023,2024,2025,2026)}
def pair(x,y): q=P[x][['g','o','cause','state']].join(P[y][['g','o']],rsuffix='_b',how='inner'); return q[q.g>=100_000]
def sums(q): ch=q.g_b/q.g-1; return dict(n=len(q),x=q.g.sum(),y=q.g_b.sum(),total=100*(q.g_b.sum()/q.g.sum()-1),median=100*ch.median(),less=100*(ch<0).mean(),fifth=100*(ch<=-.2).mean(),gone=100*(q.g_b==0).mean())
A,Z=pair(2023,2024),pair(2024,2025); m=lambda q:q.index.get_level_values(1); home=lambda q:(q.cause=='world')&(q.state.str.len()==2)
out=dict(all=dict(before=sums(A),now=sums(Z)),december=dict(before=sums(A[m(A)=='12']),now=sums(Z[m(Z)=='12'])),aid=dict(before=sums(A[home(A)]),now=sums(Z[home(Z)])),rest=dict(before=sums(A[A.cause!='world']),now=sums(Z[Z.cause!='world'])),causes={},sizes={})
for c in sorted(d.cause.unique()): a,z=sums(A[A.cause==c]),sums(Z[Z.cause==c]); out['causes'][c]={**z,'median_before':a['median'],'fifth_before':a['fifth'],'total_before':a['total'],'n_before':a['n']}
for lo,hi,l in ((1e5,5e5,'100,000 to 500,000'),(5e5,2e6,'500,000 to 2 million'),(2e6,1e7,'2 to 10 million'),(1e7,1e13,'over 10 million')): out['sizes'][l]=dict(before=sums(A[(A.g>=lo)&(A.g<hi)]),now=sums(Z[(Z.g>=lo)&(Z.g<hi)]))
# the same charities over four years, those whose year ends from March to June and that had filed for 2026 by December 18, 2026
q=P[2026][['g']].rename(columns={'g':2026})
for y in (2025,2024,2023): q=q.join(P[y][['g']].rename(columns={'g':y}),how='inner')
q=q[q.index.get_level_values(1).isin(['03','04','05','06'])]; out['spring']=[dict(a=a,b=a+1,n=int((q[a]>=1e5).sum()),total=100*(q[q[a]>=1e5][a+1].sum()/q[q[a]>=1e5][a].sum()-1),median=100*(q[q[a]>=1e5][a+1]/q[q[a]>=1e5][a]-1).median()) for a in (2023,2024,2025)]
json.dump(out,open(f'{RAW}/gov.json','w'),indent=1,default=float)
w=Z[home(Z)].reset_index(); w['government_2023']=[P[2023].g.get((e,k),np.nan) for e,k in zip(w.ein,w.m)]; w=w.rename(columns={'g':'government_2024','g_b':'government_2025','o':'other_gifts_2024','o_b':'other_gifts_2025','m':'year_ends'}); w['change']=w.government_2025-w.government_2024
w[['ein','state','year_ends','government_2023','government_2024','government_2025','change','other_gifts_2024','other_gifts_2025']].to_csv(f'{RAW}/aid.csv',index=False)
show=lambda l,r: print(f"{l:12s} n {r['n']:6d} {r['x']/1e9:7.2f} -> {r['y']/1e9:7.2f} {r['total']:6.1f}% median {r['median']:6.1f}% fifth {r['fifth']:5.1f}% gone {r['gone']:5.1f}%")
for k in ('all','rest','december','aid'): show(k+' before',out[k]['before']); show(k+' now',out[k]['now'])
print(out['spring'])
