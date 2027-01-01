"""The IRS's list of all nonprofit organizations, turned into a phone book: cleaned-up name and state, and the number of the charity behind it."""
import json, os, re, pandas as pd
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW=f'{ROOT}/raw'
STOP={'THE','INC','INCORPORATED','CORP','CORPORATION','CO','LLC','LTD','A','AN','OF','FOR','AND','AT','IN','TR','TRUST','ATTN'}
SWAP={'UNIV':'UNIVERSITY','FDN':'FOUNDATION','FOUND':'FOUNDATION','FNDN':'FOUNDATION','ASSN':'ASSOCIATION','ASSOC':'ASSOCIATION','INTL':'INTERNATIONAL',"INT'L":'INTERNATIONAL','NATL':'NATIONAL','AMER':'AMERICAN','HOSP':'HOSPITAL','CTR':'CENTER','CENTRE':'CENTER','INST':'INSTITUTE','COMM':'COMMUNITY','SOC':'SOCIETY','SVCS':'SERVICES','SVC':'SERVICE','DEPT':'DEPARTMENT','ST':'SAINT','MT':'MOUNT','CTY':'COUNTY','CNTY':'COUNTY','PHIL':'PHILANTHROPIC','MED':'MEDICAL','COLL':'COLLEGE','ACAD':'ACADEMY','SCH':'SCHOOL','MUS':'MUSEUM','US':'UNITED STATES','USA':'UNITED STATES','ORG':'ORGANIZATION'}
def key(s):
    s=re.sub(r"['’`.]",'',s.upper().replace('&',' AND ')); s=re.sub(r'\b(C/O|ATTN|DBA|FBO|F/B/O)\b.*$','',s); w=[SWAP.get(x,x) for x in re.findall(r'[A-Z0-9]+',s)]
    return ' '.join(x for x in w if x not in STOP)
def bmf():
    import glob, os
    B=pd.concat([pd.read_csv(f,dtype=str,usecols=['EIN','NAME','STATE','NTEE_CD','ASSET_AMT','REVENUE_AMT','SUBSECTION','GROUP'],keep_default_na=False) for f in sorted(glob.glob(f'{RAW}/soi/eo?.csv'))])
    B['size']=pd.to_numeric(B.REVENUE_AMT,errors='coerce').fillna(0)+pd.to_numeric(B.ASSET_AMT,errors='coerce').fillna(0); B['k']=B.NAME.map(key); B=B[B.k!='']
    return B.sort_values('size',ascending=False)
if __name__=='__main__':
    B=bmf(); B.to_pickle(f'{RAW}/bmf.pkl'); print('organizations',len(B))
    here=B.drop_duplicates(['k','STATE']).set_index(['k','STATE']).EIN.to_dict(); n=B.groupby('k').size(); any_=B.drop_duplicates('k').set_index('k').EIN.to_dict(); once=n.to_dict(); print('keys',len(any_))
    json.dump(dict(here={f'{k}|{s}':e for (k,s),e in here.items()},any=any_,once=once),open(f'{RAW}/names.json','w'))
