"""Streams the list of every e-filed return since 2009 (3.4 GB) and keeps the columns this project needs."""
import collections, csv, gzip, io, os, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW = f'{ROOT}/raw'; os.makedirs(RAW, exist_ok=True)
LIST='https://gt990datalake-rawdata.s3.amazonaws.com/Indices/990xmls/index_all_years_efiledata_xmls_created_on_2026-12-18.csv'
KEEP=['EIN','FormType','ObjectId','TaxPeriodEndDate','TaxStatus','TotalRevenueCY','TotalExpensesCY','TotalAssetsBkEOY','TotalNetAssetsBkEOY','DAF','LegalDomicileState','ReturnTs','OrganizationName']
t=time.time(); body=urllib.request.urlopen(urllib.request.Request(LIST,headers={'User-Agent':'who-gives/0.1 (+https://github.com/akbknight/who-gives)'}),timeout=600)
text=io.TextIOWrapper(io.BufferedReader(body,1<<22),'utf-8',errors='replace',newline=''); r=csv.reader(text); head=next(r); ix=[head.index(k) for k in KEEP]; fy=KEEP.index('TaxPeriodEndDate'); c=collections.Counter(); n=0
with gzip.open(f'{RAW}/lake_index.csv.gz','wt',compresslevel=3,newline='') as f:
    w=csv.writer(f); w.writerow(KEEP)
    for row in r:
        if len(row)!=len(head): c['bad']+=1; continue
        v=[row[i] for i in ix]; n+=1; c[v[1],v[fy][:4]]+=1; w.writerow(v)
        if n%1000000==0: print(n,round(time.time()-t),'s',flush=True)
print('rows',n,'bad',c.pop('bad',0),round(time.time()-t),'s')
open(f'{RAW}/lake_index.log','w').write(f'rows {n}\n')
for k in sorted(c, key=str): 
    if c[k]>2000: print(k,c[k])
