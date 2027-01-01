"""Picks which returns of charities to read, from the list that code/index.py made. Writes raw/jobs_*.tsv (EIN, last month of the year, number of the return)."""
import os, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW = f'{ROOT}/raw'
d = pd.read_csv(f'{RAW}/lake_index.csv.gz', dtype=str, usecols=['EIN', 'FormType', 'ObjectId', 'TaxPeriodEndDate', 'TaxStatus', 'TotalRevenueCY', 'DAF', 'ReturnTs', 'OrganizationName'])
d['EIN'] = d.EIN.str.zfill(9); d['end'] = d.TaxPeriodEndDate.str[:7]; d['y'] = d.end.str[:4]; d['TotalRevenueCY'] = pd.to_numeric(d.TotalRevenueCY, errors='coerce')
newest = lambda q: q.sort_values('ReturnTs').drop_duplicates(['EIN', 'end'], keep='last')
newest(d[d.FormType == '990PF']).to_pickle(f'{RAW}/lakepf.pkl')
d = newest(d[d.FormType == '990']); d.to_pickle(f'{RAW}/lake990.pkl'); d['k'] = d.EIN + d.end.str[5:]
def save(name, q): q[['EIN', 'end', 'ObjectId']].to_csv(f'{RAW}/jobs_{name}.tsv', sep='\t', header=False, index=False); print(name, len(q))

# 1. Charities with a full return for 2024 and for the same month of 2025, and at least $1 million in revenue in one of the two years
a, b = d[d.y == '2024'], d[d.y == '2025']; m = a.merge(b, on='k', suffixes=('_a', '_b')); rich = set(m[(m.TotalRevenueCY_a >= 1e6) | (m.TotalRevenueCY_b >= 1e6)].k)
save('pairs', d[d.y.isin(['2024', '2025']) & d.k.isin(rich)])
# 2. The same charities a year earlier and a year later, to see what a normal year looks like
save('years', d[d.y.isin(['2023', '2026']) & d.k.isin(rich)])
# 3. Everybody who said in a return since 2019 that it runs donor-advised funds
s = pd.read_pickle(f'{RAW}/soi.pkl'); s = s[(s.form == '990') & (s.year >= 2019) & s.daf.astype(str).str.strip().str.upper().str.startswith('Y')]
save('daf', d[d.EIN.isin(set(d[(d.DAF == 'True') & (d.y >= '2019')].EIN) | set(s.ein)) & d.y.between('2014', '2026')])
