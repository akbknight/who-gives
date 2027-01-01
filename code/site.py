"""Turns everything that was read into the small files the page uses, in data/."""
import csv, json, os, sys, collections, numpy as np, pandas as pd
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,f'{ROOT}/code'); RAW=f'{ROOT}/raw'; DATA=f'{ROOT}/data'
from where import CAUSE, MED, WORDS; from nice import nice as clean
N={}                                                   # every number the page's text uses
CEN=lambda y: f'{RAW}/census/census_{y}.jsonl'
HAND={r['ein']:r['name'] for r in csv.DictReader(open(f'{ROOT}/code/hand_names.csv'))}
lk=pd.read_pickle(f'{RAW}/lakepf.pkl').sort_values('end').drop_duplicates('EIN',keep='last').set_index('EIN').OrganizationName; med=set(lk[lk.str.contains(MED,na=False)].index); TRUST={'911663695','366030614'}
B=pd.read_pickle(f'{RAW}/bmf.pkl').drop_duplicates('EIN').set_index('EIN')
HAND.update({'311640316':'DAFgiving360 (Schwab Charitable)','237825575':'National Philanthropic Trust','110303001':'Fidelity Charitable','232888152':'Vanguard Charitable','952264067':'Los Angeles County Museum of Art','131644147':'Planned Parenthood Federation of America','470824753':'NoVo Foundation','474967720':'MassMutual Foundation','621844686':'University of Tennessee Foundation','334957856':'23andMe Research Institute','923489118':'Indiana Lifelong Learning Projects','134141945':"Michael J. Fox Foundation for Parkinson's Research",'311774905':'Goldman Sachs Philanthropy Fund','530196605':'American Red Cross','912154267':'Memorial Sloan Kettering Cancer Center','041564655':'Mass General Brigham','133433452':'Doctors Without Borders USA','131685039':'CARE','237413005':'FHI 360','911148123':'Mercy Corps','060726487':'Save the Children','951922279':'World Vision','530242652':'The Nature Conservancy','811669175':'Chan Zuckerberg Biohub','200049703':'Wikimedia Foundation','941539563':'University of California','386006309':'University of Michigan','350868188':'University of Notre Dame','741109620':'Rice University','050258809':'Brown University','942829914':'UCSF Foundation','946090626':'UC Berkeley Foundation','431634280':'CAF America','131760110':'UNICEF USA','223769097':'NSN Foundation','527082731':'Morgan Stanley Global Impact Funding Trust','262048480':'ImpactAssets','341747398':'American Endowment Foundation','352129262':'Renaissance Charitable Foundation','046010342':'Bank of America Charitable Gift Fund','581493949':'National Christian Foundation','300209280':'National Christian Foundation (Georgia)','593652538':'Raymond James Charitable','311663020':'US Charitable Gift Trust','137111099':'Bessemer Giving Fund','260724604':'Dechomai Asset Trust','995107504':'Gates Global Philanthropy','135660870':'International Rescue Committee','520811461':'ACDI/VOCA','521338892':'National Democratic Institute','132702768':'Pact','952680390':'Food for the Hungry','520846183':'Global Communities','710603560':'Winrock International','131624046':'Institute of International Education','042482188':'Management Sciences for Health','521447902':'CNFA','421591205':'Middle East Broadcasting Networks','521314847':'ADRA International','133327220':'Action Against Hunger','550914744':'Humanity & Inclusion US','521527835':'IFES','133870223':'IAVI','941191246':'The Asia Foundation'})
def name(e,fallback=''): return HAND.get(e) or clean(str(lk.get(e) or B.NAME.get(e) or fallback).upper())

# --- foundations, year by year
def census(y):
    R=pd.DataFrame([json.loads(l) for l in open(CEN(y))]); R['m']=R.end.str[5:]
    for c in ('assets','grants','paid','given_in','total'): R[c]=pd.to_numeric(R[c],errors='coerce')
    return R[~R.ein.isin(TRUST)]
S=pd.read_pickle(f'{RAW}/soi.pkl'); rows_=len(S); S=S[(S.form=='PF')&(S.end>0)].copy(); S['y']=S.end//100; S=S.sort_values(['year','line']).drop_duplicates(['ein','end'],keep='last'); S=S[~S.ein.isin(TRUST)]; years=[]
for y in (2012,2013,2014,2015,2019,2020,2021,2022,2023,2024):
    d=S[S.y==y]; k=d[~d.ein.isin(med)]; years.append(dict(year=y,source='IRS extract',foundations=len(d),assets=k.assets.sum(),grants=k.grants_us.sum(),medicine=d[d.ein.isin(med)].grants_us.sum(),received=k.contrib.sum()))
C={y:census(y) for y in (2023,2024,2025)}
c=C[2025]; k=c[~c.ein.isin(med)]; years.append(dict(year=2025,source='e-filed returns',foundations=len(c),assets=k.assets.sum(),grants=k.grants.sum(),medicine=c[c.ein.isin(med)].grants.sum(),received=k.given_in.sum()))
check={y:(C[y][~C[y].ein.isin(med)].grants.sum(),next(r['grants'] for r in years if r['year']==y)) for y in (2023,2024)}; N['efile_vs_irs']={y:round(100*a/b,1) for y,(a,b) in check.items()}
pd.DataFrame(years).round(0).astype({c:'int64' for c in ('assets','grants','medicine','received')}).to_csv(f'{DATA}/foundations_by_year.csv',index=False)
for a,b in ((2023,2024),(2024,2025)):
    m=C[a].merge(C[b],on=['ein','m'],suffixes=('_a','_b')); m=m[~m.ein.isin(med)]; g=m[(m.grants_a>0)&(m.grants_b>0)]; dd=(m.grants_b.fillna(0)-m.grants_a.fillna(0)).sort_values(ascending=False)
    N[f'f{b}']=dict(n=len(m),before=m.grants_a.sum(),after=m.grants_b.sum(),median=100*(g.grants_b/g.grants_a-1).median(),more=100*(m.grants_b.fillna(0)>m.grants_a.fillna(0)).mean(),less=100*(m.grants_b.fillna(0)<m.grants_a.fillna(0)).mean(),top10=dd.head(10).sum(),assets_before=m.assets_a.sum(),assets_after=m.assets_b.sum())
q=k.grants.fillna(0).sort_values(ascending=False); N['share100']=100*q.head(100).sum()/q.sum(); N['share1000']=100*q.head(1000).sum()/q.sum(); N['foundations2025']=len(c); N['none2025']=100*(q<=0).mean(); N['assets2025']=k.assets.sum(); N['grants2025']=k.grants.sum(); N['medicine2025']=c[c.ein.isin(med)].grants.sum()
top12=pd.concat([pd.Series({'911663695':5.287e9}),c.set_index('ein').grants]).sort_values(ascending=False).head(12); N['medicine_in_top12']=sum(e in med for e in top12.index)

# --- where the grants go
G={y:pd.read_pickle(f'{RAW}/g{y}.pkl') for y in (2024,2025)}; both=set(C[2024].merge(C[2025],on=['ein','m']).ein)-med; rows=[]
use={y:g[(g.kind=='named')&~g.twin&~g.med] for y,g in G.items()}
for y,g in G.items():                                  # some big ones put the names in an attachment that isn't in the file, so they can't be compared by cause
    t=g[~g.med&~g.twin].groupby(['ein','kind']).usd.sum().unstack(fill_value=0); q=t['no name']/t.sum(axis=1); both-=set(q[q>.1].index)
N['named_both']=len(both); N['named_same']=[use[y][use[y].ein.isin(both)].usd.sum() for y in (2024,2025)]
gov=json.load(open(f'{RAW}/gov.json'))
for cs in [a for a,_ in CAUSE]+['unknown']:
    a,b=(use[y][use[y].ein.isin(both)&(use[y].cause==cs)].usd.sum() for y in (2024,2025)); x=gov['causes'][cs]; rows.append(dict(cause=cs,foundations_2024=a,foundations_2025=b,all_foundations_2025=use[2025][use[2025].cause==cs].usd.sum(),government_2024=x['x'],government_2025=x['y'],charities=x['n'],median_before=x['median_before'],median=x['median'],fifth_before=x['fifth_before'],fifth=x['fifth']))
pd.DataFrame(rows).round(2).to_csv(f'{DATA}/causes.csv',index=False); u=use[2025]; N['named2025']=u.usd.sum(); N['cause_by_list']=100*u[u.how=='list'].usd.sum()/u.usd.sum(); N['cause_by_words']=100*u[u.how=='words'].usd.sum()/u.usd.sum(); N['lines2025']=len(G[2025]); N['lines2024']=len(G[2024])
N['people2025']=G[2025][(G[2025].kind=='people')&~G[2025].med].usd.sum(); N['noname2025']=G[2025][(G[2025].kind=='no name')].usd.sum(); us=u[u.home]; N['found']=100*us[us.to_ein.notna()].usd.sum()/us.usd.sum(); N['home2025']=us.usd.sum()
CODE={r['code']:r['name'] for r in csv.DictReader(open(f'{DATA}/country_codes.csv'))}; ab=u[~u.home].groupby('country').agg(usd=('usd','sum'),grants=('usd','size')).sort_values('usd',ascending=False).reset_index(); ab['name']=ab.country.map(CODE); ab24=use[2024][~use[2024].home].groupby('country').usd.sum(); ab['usd_2024']=ab.country.map(ab24).fillna(0).astype('int64'); N['abroad2025']=ab.usd.sum(); ab[['country','name','usd_2024','usd','grants']].to_csv(f'{DATA}/abroad.csv',index=False)
print('country codes without a name:',ab[ab.name.isna()].head(8).country.tolist())

use_b={y:use[y][use[y].ein.isin(both)] for y in use}; wa=lambda y: use_b[y][(use_b[y].cause=='world')&~use_b[y].home].usd.sum(); N['abroad_same']=[wa(2024),wa(2025)]
GOVT=r'\bMINISTRY OF (?!MERCY)|MINISTERE D|MINISTRE D|MINISTERIO D|HEALTH BUREAU|REPUBLIC OF|GOVERNMENT OF|(?:STATE|NATIONAL) PRIMARY HEALTH CARE'; go={y:use[y][~use[y].home&use[y]['to'].str.contains(GOVT)] for y in use}; N['governments_abroad']=[go[2024].usd.sum(),go[2025].usd.sum()]; BUF='476032365'; N['buffett']=[go[2024][go[2024].ein==BUF].usd.sum(),go[2025][go[2025].ein==BUF].usd.sum()]
six=go[2025][(go[2025].ein==BUF)&go[2025]['to'].str.contains('HEALTH AND SOCIAL WELFARE NIGE|OROMIA|BURKINA|RWANDA|SIERRA LEONE|TOGO')]; N['buffett_six']=six.usd.sum()

# --- donor-advised funds
D=pd.read_pickle(f'{RAW}/daf.pkl'); t=D[D.y.between(2020,2025)].groupby('y').agg(sponsors=('ein','nunique'),got=('got','sum'),gave=('gave','sum'),held=('held','sum')).reset_index().rename(columns={'y':'year'}); t.to_csv(f'{DATA}/funds_by_year.csv',index=False); SP=set(D[D.y>=2023].ein)
a=D[D.y==2024].drop_duplicates('ein',keep='last').set_index('ein'); b=D[D.y==2025].drop_duplicates('ein',keep='last').set_index('ein'); s=b.nlargest(40,'held').reset_index(); s['name']=[name(e) for e in s.ein]
for f in ('got','gave','held'): s[f+'_2024']=s.ein.map(a[f])
s[['ein','name','end','got','gave','held','got_2024','gave_2024','held_2024']].to_csv(f'{DATA}/fund_sponsors.csv',index=False)
m_=pd.concat([D[D.y==2024].groupby('ein').held.sum(),D[D.y==2025].groupby('ein').gave.sum()],axis=1,join='inner'); N['funds_payout']=100*m_.gave.sum()/m_.held.sum()   # what came out in 2025, of what the same sponsors held a year before
toF=u[u.to_ein.isin(SP)]; big=b.nlargest(40,'held').index; N['to_big_sponsors']=u[u.to_ein.isin(big)].usd.sum(); N['to_big_sponsors_same']=[use_b[y][use_b[y].to_ein.isin(big)].usd.sum() for y in (2024,2025)]; N['to_big_sponsors_2024']=use[2024][use[2024].to_ein.isin(big)].usd.sum()

# --- the lookup: the 1,000 biggest givers and the 3,000 biggest receivers
W=G[2025][~G[2025].twin]; lab=lambda r: name(r.to_ein,r['to']) if r.to_ein else clean(r['to'])
top=c[~c.ein.isin(med)].sort_values('end').drop_duplicates('ein',keep='last').sort_values('grants',ascending=False).head(1000); W1=W[W.ein.isin(set(top.ein))].copy(); W1['who']=W1.to_ein.where(W1.to_ein.notna(),W1['to']); givers=[]
g5=W1.groupby(['ein','who'],sort=False).agg(usd=('usd','sum'),n=('usd','size'),to=('to','first'),to_ein=('to_ein','first'),kind=('kind','first')).reset_index().sort_values('usd',ascending=False); cause=W1[W1.kind=='named'].groupby(['ein','cause']).usd.sum().reset_index().sort_values('usd',ascending=False).drop_duplicates('ein').set_index('ein'); prev=C[2024].sort_values('end').drop_duplicates('ein',keep='last').set_index('ein').grants
by={e:x for e,x in g5.groupby('ein',sort=False)}; cnt=W1.groupby('ein').size()
for r in top.itertuples():
    L=[]; 
    for x in (by[r.ein].head(5).itertuples() if r.ein in by else ()): L.append([{'people':'Single people','no name':'No names in the return'}.get(x.kind) or (name(x.to_ein,x.to) if x.to_ein else clean(x.to)),int(x.usd)])
    st=B.STATE.get(r.ein) or ''; givers.append([r.ein,name(r.ein,r.name),st if isinstance(st,str) else '',r.end,int(r.grants or 0),int(prev[r.ein]) if r.ein in prev.index and pd.notna(prev[r.ein]) else None,int(r.assets) if pd.notna(r.assets) else None,int(cnt.get(r.ein,0)),L])
json.dump(givers,open(f'{DATA}/givers.json','w'),separators=(',',':'),ensure_ascii=False)
H=W[(W.kind=='named')&W.home&W.to_ein.notna()]; T=H.groupby('to_ein').usd.agg(['sum','size']).sort_values('sum',ascending=False).head(3000); H24=use[2024][use[2024].home].groupby('to_ein').usd.sum(); H2=H[H.to_ein.isin(T.index)].groupby(['to_ein','ein']).usd.sum().reset_index().sort_values('usd',ascending=False); by={e:x for e,x in H2.groupby('to_ein',sort=False)}; receivers=[]
byn={c:a for a,cs in CAUSE for c in cs}
for e,(tot,n) in T.iterrows(): st=B.STATE.get(e); receivers.append([e,name(e),st if isinstance(st,str) else '',('funds' if e in big else byn.get(str(B.NTEE_CD.get(e) or ' ')[:1]) or next((a for a,p in WORDS if p.search(str(B.NAME.get(e)))),'unknown')),int(tot),int(H24.get(e,0)),int(by[e].ein.nunique()),[[name(x.ein),int(x.usd)] for x in by[e].head(5).itertuples()]])
json.dump(receivers,open(f'{DATA}/receivers.json','w'),separators=(',',':'),ensure_ascii=False)

# --- American charities that work abroad
aid=pd.read_csv(f'{RAW}/aid.csv',dtype={'ein':str}); E=set(aid.ein)
for y in (2024,2025): aid[f'foundations_{y}']=aid.ein.map(use[y][use[y].to_ein.isin(E)].groupby('to_ein').usd.sum()).fillna(0).astype('int64')
aid['name']=[name(e) for e in aid.ein]; aid=aid.sort_values('change'); aid.to_csv(f'{DATA}/aid_charities.csv',index=False)
N['aid']=dict(n=len(aid),gov_2024=aid.government_2024.sum(),gov_2025=aid.government_2025.sum(),f_2024=aid.foundations_2024.sum(),f_2025=aid.foundations_2025.sum(),other_2024=aid.other_gifts_2024.sum(),other_2025=aid.other_gifts_2025.sum())
N['gov']=gov
import gzip, re
count=lambda f: sum(1 for _ in gzip.open(f,'rt'))-1
N['read']=dict(extracts=rows_,listed=int(re.search(r'^rows (\d+)',open(f'{RAW}/lake_index.log').read(),re.M)[1]),foundations={y:sum(1 for _ in open(CEN(y))) for y in (2023,2024,2025)},grants=len(G[2024])+len(G[2025]),charities=sum(count(f'{RAW}/{f}_lines.tsv.gz') for f in ('pairs','years')),funds=count(f'{RAW}/daf_lines.tsv.gz'))
g=lambda e,y: next(r.grants for r in C[y][C[y].ein==e].itertuples()); N['gates']=[g('562618866',2024),g('562618866',2025)]
json.dump(N,open(f'{DATA}/numbers.json','w'),indent=1,default=float); print(json.dumps({k:v for k,v in N.items() if k!='gov'},indent=1,default=float))
