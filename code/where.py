"""Adds up the foundations' grants of one year: by receiver, cause, state, country, and for each giver its biggest receivers. Usage: where.py 2025"""
import bisect, collections, json, os, re, sys, warnings, pandas as pd, numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,f'{ROOT}/code'); from names import key; RAW=f'{ROOT}/raw'
warnings.filterwarnings('ignore')
# names that stand for one charity, looked up by hand in the IRS list
ALIAS=[(r'FIDELITY (INVESTMENTS )?CHARIT|^FIDELITY DONOR|FIDELITY GIFT FUND','110303001'),(r'SCHWAB CHARIT|CHARLES SCHWAB (CHARIT|DONOR)|DAF ?GIVING ?360|DONOR ADVISED CHARITABLE GIVING','311640316'),(r'NATIONAL PHILANTHROPIC TRUST','237825575'),(r'VANGUARD CHARIT','232888152'),(r'^(LACMA|LA COUNTY MUSEUM OF ART|LOS ANGELES COUNTY MUSEUM OF ART|MUSEUM ASSOCIATES)\b','952264067'),
 (r'^(LELAND )?STANFORD( JUNIOR)? UNIVERSITY$|BOARD OF TRUSTEES OF THE LELAND','941156365'),(r'^HARVARD (UNIVERSITY|COLLEGE)|PRESIDENT (AND|&) FELLOWS OF HARVARD','042103580'),(r'^(TRUSTEES OF )?COLUMBIA UNIVERSITY','135598093'),(r'^(TRUSTEES OF THE |TRUSTEES OF )?UNIVERSITY OF PENNSYLVANIA','231352685'),(r'^NYU LANGONE','133971298'),(r'MASSACHUSETTS GENERAL HOSPITAL|^MASS(ACHUSETTS)? GENERAL BRIGHAM','041564655'),(r'^(WILLIAM MARSH )?RICE UNIVERSITY','741109620'),(r'^BROWN UNIVERSITY','050258809'),(r'^UNIVERSITY OF NOTRE DAME','350868188'),
 (r'^UCSF F|UNIVERSITY OF CALIFORNIA,? SAN FRANCISCO F','942829914'),(r'^PLANNED PARENTHOOD FEDERATION OF AMERICA','131644147'),(r'^(THE )?AMERICAN (NATIONAL )?RED CROSS','530196605'),(r'^(MIT|MASSACHUSETTS INSTITUTE OF TECHNOLOGY)\b','042103594'),(r'^(TRUSTEES OF )?PRINCETON UNIVERSITY','210634501'),(r'^YALE UNIVERSITY','060646973'),(r'^(THE )?JOHNS HOPKINS UNIVERSITY','520595110'),(r'OHSU F|OREGON HEALTH (AND|&) SCIENCE UNIVERSITY F','237083114'),(r'HOLY NAME MEDICAL CENTER','221487322'),(r'ANN ARBOR AREA COMMUNITY F','386087967'),(r'NORTHWESTERN MEMORIAL (F|H)','364724966'),(r'INDIANA COMMUNITY DEVEL','932121954'),
 (r'^MERCY CORPS|^PROSPER GLOBAL','911148123'),(r'^CARE( USA| INC)?$|COOPERATIVE FOR (ASSISTANCE|AMERICAN REL)','131685039'),(r'^(MEDECINS SANS|DOCTORS WITHOUT BORDERS( USA| INC|,? USA,? INC)?$)','133433452'),(r'^WORLD VISION','951922279'),(r'^OXFAM.AMERICA','237069110'),(r'^AMERICARES','061008595'),(r'FHI ?360|FAMILY HEALTH INTERNATIONAL','237413005'),(r'^SAVE THE CHILDREN','060726487'),
 (r'^UC BERKELEY F|UNIVERSITY OF CALIFORNIA,? BERKELEY F','946090626'),(r'^(THE )?SMITHSONIAN( INSTITUTION| INSTITUTE)?$|^SMITHSONIAN INSTITUTION','530206027'),(r'^OKC COMMUNITY FOUNDATION','237024262'),(r'^(THE )?UNIVERSITY OF TENNESSEE FOUNDATION','621844686'),(r'^ROCKE?R?FELLER PHILANTHROPY A','133615533'),(r'GOLDMAN SACHS PHILANTHROPY FUND|^GS DONOR ADVISED','311774905')]
ALIAS=[(re.compile(a),b) for a,b in ALIAS]
TWIN={('911663695','562618866'),('366030614','381359264')}                                     # a trust that only holds the money of the foundation with the same name
MED=re.compile(r'PATIENT ASSIST|PATIENT FOUND|PATIENT ACCESS|SANOFI CARES|BOEHRINGER INGELHEIM CARES|TEVA CARES|LILLY CARES|AMGEN SAFETY NET|GENZYME CHARITABLE|ALEXION ACCESS',re.I)
NONAME=re.compile(r'^(SEE |TOTALS?$|VARIOUS|ATTACH|STATEMENT|SCHEDULE|N/?A$|NONE|UNKNOWN|HIPP?A |HIPAA|ELIGIBLE PATIENT|UNDER THE HEALTH|DONATIONS? |INDIVIDUALS?$|PATIENTS?$|MISC)|SEE ATTACH|ATTACHED (LIST|SCHED|STATE)',re.I)
CAUSE=[('education','B'),('religion','X'),('health','EFGH'),('human','IJKLMNOP'),('arts','A'),('nature','CD'),('world','Q'),('funds','T'),('public','RSUVWY')]
WORDS=[('education',r'UNIVERSITY|COLLEGE|SCHOOL|ACADEMY|SCHOLAR|EDUCATION|STUDENT|TEACH|ALUMNI|CHARTER'),('religion',r'CHURCH|MINISTR|DIOCESE|SYNAGOGUE|CONGREGATION|TEMPLE|PARISH|CHABAD|CHRIST|GOSPEL|BIBLE|YESHIVA|JEWISH CENTER|SEMINARY|BAPTIST|LUTHERAN|CATHOLIC|EPISCOPAL|PRESBYTERIAN|METHODIST|MOSQUE|ISLAMIC'),('health',r'HOSPITAL|MEDICAL|HEALTH|CANCER|CLINIC|DISEASE|HOSPICE|ALZHEIMER|DIABETES|HEART|BIOHUB|RESEARCH INST'),('arts',r'MUSEUM|THEAT|SYMPHONY|OPERA|BALLET|ORCHESTRA|ARTS?\b|LIBRARY|PUBLIC RADIO|MUSIC|HISTORICAL'),('nature',r'CONSERVANCY|WILDLIFE|ANIMAL|HUMANE|ZOO|AQUARIUM|CLIMATE|ENVIRONMENT|LAND TRUST|RIVER|AUDUBON|NATURE|PARKS?\b'),('human',r'FOOD|HOMELESS|SHELTER|YMCA|YWCA|BOYS (AND|&) GIRLS|BOY SCOUT|GIRL SCOUT|HABITAT FOR|SALVATION ARMY|RED CROSS|YOUTH|FAMILY|CHILDREN|HOUSING|RECREATION|FIRE DEP|FIRE CO'),('funds',r'UNITED WAY|COMMUNITY FOUNDATION|DONOR ADVISED|PHILANTHROP|CHARITABLE (FUND|GIFT|FOUNDATION)'),('public',r'^(CITY|TOWN|VILLAGE|COUNTY|STATE|BOROUGH|TOWNSHIP) OF|VETERAN|RIGHTS|LEGAL|COMMUNITY DEV')]
WORDS=[(a,re.compile(b)) for a,b in WORDS]
def load(Y):
    N=json.load(open(f'{RAW}/names.json')); B=pd.read_pickle(f'{RAW}/bmf.pkl').drop_duplicates('EIN').set_index('EIN')
    g=pd.read_csv(f'{RAW}/grants/pf_{Y}.tsv.gz',sep='\t',header=None,names=['ein','to','city','state','country','usd','why','status'],dtype={'ein':str},keep_default_na=False,quoting=3)
    name=pd.read_pickle(f'{RAW}/lakepf.pkl').sort_values('end').drop_duplicates('EIN',keep='last').set_index('EIN').OrganizationName.to_dict()
    g['giver']=g.ein.map(name).fillna(''); g['med']=g.giver.str.contains(MED)
    U=pd.Series(g['to'].unique()); K=dict(zip(U,U.map(key))); A={t:next((e for p,e in ALIAS if p.search(t)),None) for t in U}
    cut={t:key(re.split(r'\(| - | DBA | C/O |/',t)[0]) for t in U}; sortk=collections.defaultdict(dict); pre=collections.defaultdict(list)
    for ks,e in N['here'].items():
        k,s=ks.rsplit('|',1); sortk[s].setdefault(' '.join(sorted(k.split())),e); pre[s].append(k)
    for s in pre: pre[s].sort()
    memo={}
    def find(t,s):
        if (t,s) in memo: return memo[t,s]
        r=A[t]
        for k in dict.fromkeys((K[t],cut[t])):
            if r or not k: continue
            r=N['here'].get(f'{k}|{s}') or (N['any'].get(k) if (s=='' or N['once'].get(k)==1 or k.count(' ')>=2) else None) or sortk[s].get(' '.join(sorted(k.split())))
            if not r and k.count(' ')>=1 and len(k)>=12 and s:                                     # the IRS cuts long names, or the giver left the last word out
                L=pre[s]; i=bisect.bisect_left(L,k); c=[x for x in L[i:i+6] if x.startswith(k+' ')]
                if len(c)==1: r=N['here'][f'{c[0]}|{s}']
                elif i and k.startswith(L[i-1]+' ') and L[i-1].count(' ')>=2: r=N['here'][f'{L[i-1]}|{s}']
        memo[t,s]=r; return r
    g['kind']=np.select([g.med,g['to']=='A PERSON',g['to'].str.contains(NONAME)],['medicine','people','no name'],'named'); home=g.country.isin(['','US'])
    g['to_ein']=[find(t,s) if kd=='named' and h else None for t,s,kd,h in zip(g['to'],g.state,g.kind,home)]; g['home']=home
    g['twin']=[(a,b) in TWIN for a,b in zip(g.ein,g.to_ein)]; g.loc[(g.ein=='911663695')|(g.ein=='366030614'),'twin']=True
    nt=B.NTEE_CD.to_dict(); byn={c:a for a,cs in CAUSE for c in cs}; w={}
    def cause(e,t):
        c=byn.get((nt.get(e) or ' ')[0]) if e else None
        if c: return c,'list'
        if t not in w: w[t]=next((a for a,p in WORDS if p.search(t)),None)
        return (w[t],'words') if w[t] else ('unknown','')
    c=[cause(e,t) for e,t in zip(g.to_ein,g['to'])]; g['cause']=[x[0] for x in c]; g['how']=[x[1] for x in c]; g.loc[~g.home,'cause']='world'; g.loc[g.kind!='named','cause']=''
    return g,B
if __name__=='__main__':
    Y=sys.argv[1]; g,B=load(Y); T=lambda q: round(q.usd.sum()/1e9,2)
    print(Y,'all',T(g),'| medicine',T(g[g.med]),'| twin',T(g[g.twin]),'| people',T(g[g.kind=='people']),'| no name',T(g[g.kind=='no name']))
    n=g[(g.kind=='named')&~g.twin]; us=n[n.home]; f=us[us.to_ein.notna()]; print('named',T(n),'abroad',T(n[~n.home]),'US',T(us),'in the IRS list',T(f),round(f.usd.sum()/us.usd.sum(),3),'of lines',round(len(f)/len(us),3)); print('cause by list',round(n[n.how=='list'].usd.sum()/n.usd.sum(),3),'by words',round(n[n.how=='words'].usd.sum()/n.usd.sum(),3))
    print((n.groupby('cause').usd.sum()/1e9).round(2).to_dict()); print(us[us.to_ein.isna()].groupby('to').usd.sum().nlargest(25)/1e6)
    t=f.groupby('to_ein').usd.sum().nlargest(70); print('\n'.join(f"{e} {round(v/1e6)} {B.NAME.get(e)} | {f[f.to_ein==e].groupby('to').usd.sum().idxmax()} | {f[f.to_ein==e]['to'].nunique()} names" for e,v in t.items()))
    g.to_pickle(f'{RAW}/g{Y}.pkl')
