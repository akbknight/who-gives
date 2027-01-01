"""Donor-advised funds by year, from Schedule D of every sponsor's return. Writes raw/daf.pkl."""
import os, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW = f'{ROOT}/raw'
d = pd.read_csv(f'{RAW}/daf_lines.tsv.gz', sep='\t', dtype={'ein': str, 'end': str}); N = ['DonorAdvisedFundsHeldCnt', 'DonorAdvisedFundsContriAmt', 'DonorAdvisedFundsGrantsAmt', 'DonorAdvisedFundsVlEOYAmt']
for c in N: d[c] = pd.to_numeric(d[c], errors='coerce')
d = d[d[N].notna().any(axis=1)].rename(columns=dict(zip(N, ['n', 'got', 'gave', 'held']))); d['y'] = d.end.str[:4].astype(int)
t = d.groupby('y').agg(sponsors=('ein', 'nunique'), got=('got', 'sum'), gave=('gave', 'sum'), held=('held', 'sum')); t[['got', 'gave', 'held']] /= 1e9; print(t.round(2).to_string()); d.to_pickle(f'{RAW}/daf.pkl')
