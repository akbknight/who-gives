"""Reads every private foundation's return (Form 990-PF) for the years asked and keeps a few numbers from each.

python3 code/census.py 2023 2024 2025

The list of returns and the files come from GivingTuesday's 990 data lake, a public copy of what the IRS puts online.
Nothing is saved but the numbers, in raw/census/census_<year>.jsonl. A year means: the return's year ended in it."""
import concurrent.futures as cf, csv, io, json, os, sys, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = f'{ROOT}/raw/census'
LAKE = 'https://gt990datalake-rawdata.s3.amazonaws.com'; LIST = f'{LAKE}/Indices/990xmls/index_all_years_efiledata_xmls_created_on_2026-12-18.csv'
UA = {'User-Agent': 'who-gives/0.1 (+https://github.com/akbknight/who-gives)'}
def get(url, timeout=120): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)

tag = lambda e: e.tag.rsplit('}', 1)[-1]
FIELDS = {'assets': 'FMVAssetsEOYAmt', 'given_in': 'ContriRcvdRevAndExpnssAmt', 'grants': 'ContriPaidDsbrsChrtblAmt'}
WANT = {v: k for k, v in FIELDS.items()}

def read(xml):
    r = ET.fromstring(xml); pf = next((e for e in r.iter() if tag(e) == 'IRS990PF'), None)
    if pf is None: return None
    o = {}; f = next(e for e in r.iter() if tag(e) == 'Filer'); o['name'] = ' '.join((x.text or '') for b in f if tag(b).startswith('BusinessName') for x in b).strip()
    o['home'] = next((tag(b)[:2] for b in f if tag(b) in ('USAddress', 'ForeignAddress')), ''); n = total = 0
    for e in pf.iter():
        t = tag(e)
        if t in WANT and WANT[t] not in o and e.text: o[WANT[t]] = e.text.strip()
        elif t == 'QualifyingDistributionsAmt' and 'paid' not in o: o['paid'] = e.text
        elif t == 'GrantOrContributionPdDurYrGrp':
            a = next((x.text for x in e.iter() if tag(x) == 'Amt'), 0); n += 1
            try: total += float(a or 0)
            except ValueError: pass
    o.update(n=n, total=total); return o

def one(job):
    ein, end, obj, url = job
    for k in range(4):
        try:
            o = read(get(url, 90).read())
            return json.dumps({'ein': ein, 'end': end, 'object': obj, **o}) if o else None
        except urllib.error.HTTPError as x:
            if x.code in (403, 404): return None
        except ET.ParseError: return None
        except Exception: time.sleep(1 + k)
    return None

def batch(jobs):
    with cf.ThreadPoolExecutor(16) as pool: return [x for x in pool.map(one, jobs) if x], len(jobs)

def jobs_for(years):
    """The newest version of each return whose year ended in one of the years."""
    best = {}; body = get(LIST, 600); head = body.readline().decode().strip().split(',')
    lines = (x.decode('utf-8', 'replace') for x in io.BufferedReader(body, 1 << 20) if b',990PF' in x)          # the list has every form since 2009, 3.4 GB
    for r in csv.DictReader(lines, head):
        if not (r['FormType'] or '').startswith('990PF') or (r['TaxPeriodEndDate'] or '')[:4] not in years: continue
        k = (r['EIN'].zfill(9), r['TaxPeriodEndDate'][:7]); v = (r['ReturnTs'], r['ObjectId'], r['URL'])
        if k not in best or v > best[k]: best[k] = v
    return [(e, p, v[1], v[2]) for (e, p), v in sorted(best.items())]

def main(years):
    os.makedirs(OUT, exist_ok=True); t = time.time(); J = jobs_for(years); print(len(J), 'returns listed', round(time.time() - t), 's', flush=True)
    for y in years:
        L = [j for j in J if j[1][:4] == y]; parts = [L[i:i + 400] for i in range(0, len(L), 400)]; done = kept = 0
        with open(f'{OUT}/census_{y}.jsonl', 'w') as f, cf.ProcessPoolExecutor(os.cpu_count()) as pool:
            for out, n in pool.map(batch, parts):
                f.writelines(x + '\n' for x in out); done += n; kept += len(out)
                if done % 8000 < 400: print(y, done, 'of', len(L), 'kept', kept, round(time.time() - t), 's', flush=True)
        print(y, 'finished:', kept, 'of', len(L), flush=True)
if __name__ == '__main__': main(sys.argv[1:] or ['2025'])
