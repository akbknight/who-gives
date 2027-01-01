"""Reads every grant line in every private foundation's return (Form 990-PF) whose year ended in the year asked.
Names of people who got a grant are never kept: they become A PERSON.

python3 code/grants.py 2024 2025"""
import concurrent.futures as cf, gzip, json, os, re, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC=f'{ROOT}/raw/census'; OUT=f'{ROOT}/raw/grants'; LAKE='https://gt990datalake-rawdata.s3.amazonaws.com/EfileData/XmlFiles/'
UA={'User-Agent':'who-gives/0.1 (+https://github.com/akbknight/who-gives)'}; tag=lambda e:e.tag.rsplit('}',1)[-1]; clean=lambda s:re.sub(r'\s+',' ',(s or '')).strip().replace('\t',' ')
def rows(xml,ein):
    out=[]
    r=ET.fromstring(xml)
    for g in r.iter():
        if tag(g)!='GrantOrContributionPdDurYrGrp': continue
        d={}; 
        for x in g.iter():
            if not len(x): d.setdefault(tag(x),x.text or '')
        try: a=float(d.get('Amt') or 0)
        except ValueError: a=0
        if not a: continue
        who=clean(f"{d.get('BusinessNameLine1Txt','')} {d.get('BusinessNameLine2Txt','')}").upper() or ('A PERSON' if d.get('RecipientPersonNm') else '')
        out.append('\t'.join([ein,who[:90],clean(d.get('CityNm')).upper()[:30],clean(d.get('StateAbbreviationCd'))[:2],clean(d.get('CountryCd'))[:2],str(int(a)),clean(d.get('GrantOrContributionPurposeTxt')).upper()[:110],clean(d.get('RecipientFoundationStatusTxt')).upper()[:12]]))
    return out
def one(job):
    ein,obj,irs=job
    if irs:
        try: return rows(open(f'{SRC}/irs/{obj}_public.xml','rb').read(),ein)
        except Exception: return None
    for k in range(4):
        try: return rows(urllib.request.urlopen(urllib.request.Request(f'{LAKE}{obj}_public.xml',headers=UA),timeout=90).read(),ein)
        except urllib.error.HTTPError as x:
            if x.code in (403,404): return None
        except ET.ParseError: return None
        except Exception: time.sleep(1+k)
    return None
def batch(jobs):
    with cf.ThreadPoolExecutor(20) as pool: got=list(pool.map(one,jobs))
    return [x for g in got if g for x in g], sum(g is None for g in got), len(jobs)
def main(y):
    t=time.time(); J=[]
    for line in open(f'{SRC}/census_{y}.jsonl'):
        o=json.loads(line)
        if o['n']: J.append((o['ein'],o['object'],bool(o.get('irs'))))
    parts=[J[i:i+300] for i in range(0,len(J),300)]; done=lost=lines=0; print(y,len(J),'returns with grants',flush=True)
    with gzip.open(f'{OUT}/pf_{y}.tsv.gz','wt',compresslevel=3) as f, cf.ProcessPoolExecutor(os.cpu_count()) as pool:
        for out,bad,n in pool.map(batch,parts):
            f.writelines(x+'\n' for x in out); done+=n; lost+=bad; lines+=len(out)
            if done%9000<300: print(y,done,'of',len(J),'lost',lost,'grants',lines,round(time.time()-t),'s',flush=True)
    print(y,'finished',done,'lost',lost,'grants',lines,round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for y in sys.argv[1:] or ['2024','2025']: main(y)
