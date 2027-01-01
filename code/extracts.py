"""Reads the IRS's yearly extracts of every Form 990, 990-EZ and 990-PF it processed from 2012 to 2025 and keeps a few columns of each line."""
import glob, os, re, sys, time, pandas as pd, numpy as np
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'raw'); X=OUT+'/soi/x'
M={'990':{'ein':['ein'],'end':['tax_pd','tax_prd','taxpd'],'sub':['subseccd'],'contrib':['totcntrbgfts'],'program':['totprgmrevnue'],'revenue':['totrevenue'],'expenses':['totfuncexpns'],'assets':['totassetsend'],'net':['totnetassetend'],'grants_us':['grntstogovt'],'grants_people':['grnsttoindiv'],'grants_abroad':['grntstofrgngovt'],'staff':['noemplyeesw3cnt'],'daf':['dnradvisedfundscd']},
   'EZ':{'ein':['ein'],'end':['taxpd','tax_prd','tax_pd','taxprd','a_tax_prd'],'sub':['subseccd','subcd'],'contrib':['totcntrbs','totcntrbgfts'],'program':['prgmservrev'],'revenue':['totrevnue','totrevenue'],'expenses':['totexpns'],'assets':['totassetsend'],'net':['totnetassetsend','totnetassetend']},
   'PF':{'ein':['ein'],'end':['tax_prd'],'sub':['subcd'],'contrib':['grscontrgifts'],'revenue':['totrcptperbks'],'expenses':['totexpnspbks'],'assets':['fairmrktvaleoy'],'book':['totassetsend'],'grants_us':['contrpdpbks'],'due':['distribamt'],'operating':['operatingcd']}}
def kind(p):
    b=os.path.basename(p).lower()
    return 'PF' if '990pf' in b else 'EZ' if 'ez' in b else '990'
parts=[]; log=[]
for p in sorted(glob.glob(X+'/*'),key=lambda p:re.search(r'(\d\d)',os.path.basename(p))[1]+kind(p)):
    y=2000+int(re.search(r'(\d\d)',os.path.basename(p))[1]); k=kind(p); head=open(p,encoding='latin-1').readline(); sep=',' if p.endswith('.csv') else r'\s+'
    cols=[c.strip().strip('"') for c in (head.split(',') if sep==',' else head.split())]; low=[c.lower() for c in cols]; pick={}
    for name,alts in M[k].items():
        c=next((cols[low.index(a)] for a in alts if a in low),None)
        if c: pick[c]=name
    d=pd.read_csv(p,sep=sep,usecols=list(pick),dtype=str,encoding='latin-1',engine='c',on_bad_lines='skip').rename(columns=pick); n=len(d)
    for c in d.columns:
        if c not in ('ein','end','sub','daf','operating'): d[c]=pd.to_numeric(d[c],errors='coerce').astype('float64')
    d['ein']=d['ein'].str.replace(r'\D','',regex=True).str.zfill(9); d['end']=pd.to_numeric(d['end'],errors='coerce').fillna(0).astype('int32'); d['form']=k; d['year']=y; d['line']=np.arange(n)
    parts.append(d); log.append((y,k,n,sorted(set(M[k])-set(pick.values())))); print(y,k,n,'missing:',log[-1][3],flush=True)
D=pd.concat(parts,ignore_index=True); 
for c in ('sub','daf','operating'): D[c]=D[c].astype('category')
D.to_pickle(OUT+'/soi.pkl'); print('lines',len(D))
