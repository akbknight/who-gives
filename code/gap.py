"""Adds the returns that the public copy lacks.

GivingTuesday's list of December 18, 2026 has none of the private foundations' returns from three of the IRS's own batches
(one of May 2026 with Lilly Endowment in it, two of September and October 2025). They're on irs.gov, so this takes them from there.
Run it after code/census.py. It needs the command unzip, because Python can't open these zip files."""
import collections, concurrent.futures as cf, csv, datetime, glob, io, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET
from census import LIST, OUT, get, read, tag
IRS = 'https://apps.irs.gov/pub/epostcard/990/xml'; HERE = f'{OUT}/irs'
ZIPS = {'2026_TEOS_XML_05A': '2026_TEOS_XML_05B', '2026_TEOS_XML_06A': '2026_TEOS_XML_06A', '2025_TEOS_XML_09A': '2025_TEOS_XML_09A', '2025_TEOS_XML_10A': '2025_TEOS_XML_10A'}      # batch in the IRS's list -> the file that really has it

def lake():
    """Every 990-PF return in the public copy: object number -> (foundation, last month of its year, time of filing)"""
    path = f'{OUT}/lake_990pf.csv'
    if not os.path.exists(path):
        body = get(LIST, 600); head = body.readline().decode().strip().split(',')
        with open(path, 'w') as f:
            w = csv.writer(f)
            for r in csv.DictReader((x.decode('utf-8', 'replace') for x in io.BufferedReader(body, 1 << 20) if b',990PF' in x), head):
                if (r['FormType'] or '').startswith('990PF'): w.writerow([r['ObjectId'], r['EIN'].zfill(9), r['TaxPeriodEndDate'][:7], r['ReturnTs']])
    return {o: (e, p, t) for o, e, p, t in csv.reader(open(path))}

def missing(have):
    out = collections.defaultdict(list)
    for y in (2024, 2025, 2026):
        path = f'{OUT}/index_{y}.csv'
        if not os.path.exists(path): open(path, 'wb').write(get(f'{IRS}/{y}/index_{y}.csv', 600).read())
        for r in csv.DictReader(open(path, encoding='utf-8', errors='replace')):
            if r['RETURN_TYPE'].startswith('990PF') and r['OBJECT_ID'] not in have: out[r['XML_BATCH_ID']].append((r['OBJECT_ID'], r['EIN'].zfill(9), f"{r['TAX_PERIOD'][:4]}-{r['TAX_PERIOD'][4:]}"))
    return out

def fetch(batch, objects):
    name = ZIPS[batch]; path = f'{HERE}/{name}.zip'; os.makedirs(HERE, exist_ok=True); want = [o for o in objects if not os.path.exists(f'{HERE}/{o}_public.xml')]
    if not want: return
    if not os.path.exists(path): open(path, 'wb').write(get(f'{IRS}/{batch[:4]}/{name}.zip', 600).read())
    for i in range(0, len(want), 2000): subprocess.run(['unzip', '-q', '-o', '-j', path, *[f'{o}_public.xml' for o in want[i:i + 2000]], '-d', HERE], check=False, capture_output=True)

def one(job):
    obj, ein, end = job
    try: xml = open(f'{HERE}/{obj}_public.xml', 'rb').read(); o = read(xml); ts = next(e.text for e in ET.fromstring(xml).iter() if tag(e) == 'ReturnTs')
    except (OSError, ET.ParseError, StopIteration): return None
    return {'ein': ein, 'end': end, 'object': obj, **o, 'filed': ts, 'irs': True} if o else None

def main():
    have = lake(); M = missing(have); print({b: len(v) for b, v in M.items()})
    for b, v in M.items(): fetch(b, [x[0] for x in v])
    jobs = [x for v in M.values() for x in v]
    with cf.ProcessPoolExecutor(os.cpu_count()) as pool: got = [o for o in pool.map(one, jobs, chunksize=200) if o]
    print(len(jobs), 'returns missing in the public copy,', len(got), 'read from the IRS'); when = lambda t: datetime.datetime.fromisoformat(t)
    for path in sorted(glob.glob(f'{OUT}/census_20*.jsonl')):
        y = path[-10:-6]; rows = {}; added = newer = older = 0
        for line in open(path):
            o = json.loads(line)
            if not o.get('irs'): rows[o['ein'], o['end']] = o
        for o in got:
            if o['end'][:4] != y: continue
            k = o['ein'], o['end']; old = rows.get(k)
            if not old: rows[k] = o; added += 1
            elif when(o['filed']) > when(old.get('filed') or have[old['object']][2]): rows[k] = o; newer += 1
            else: older += 1
        with open(path, 'w') as f: f.writelines(json.dumps(o) + '\n' for o in rows.values())
        print(y, 'added', added, '| newer version than the public copy', newer, '| older version, not used', older, '| now', len(rows))
if __name__ == '__main__': main()
