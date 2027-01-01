"""Puts the numbers from data/ into src/page.html and writes index.html. python3 code/build.py"""
import csv, html, json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DATA = f'{ROOT}/data'
N = json.load(open(f'{DATA}/numbers.json')); read = lambda f: list(csv.DictReader(open(f'{DATA}/{f}.csv'))); esc = lambda s: html.escape(str(s), quote=True)
G, AID, F, F0 = N['gov'], N['aid'], N['f2025'], N['f2024']

def usd(v):
    """$1.55 billion, $273 million"""
    n, w = (v / 1e9, 'billion') if v >= 1e9 else (v / 1e6, 'million')
    return f"${n:,.0f} {w}" if n >= 200 or (w == 'million' and n >= 100) else f"${n:,.1f} {w}" if n >= 10 else f"${n:,.2f} {w}"
big = lambda v: f'${v / 1e12:.2f} trillion' if v >= 1e12 else f'${v / 1e9:.1f} billion'
num = lambda v: f'{v:,.0f}'; pct = lambda v: f'{v:.1f}%'; change = lambda v: f"{'+' if v > 0.05 else '&minus;' if v < -0.05 else ''}{abs(v):.1f}%"; mil = lambda v: f'{v / 1e6:,.0f}'; bil = lambda v: f'{v / 1e9:,.1f}'
signed = lambda v, d=0: f"{'+' if v > 0 else '&minus;'}{abs(v):,.{d}f}"
WORD = {5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight'}

def bars(rows, fmt):
    top = max(v for _, v in rows)
    return ''.join(f'<tr{" class=win" if i == 0 else ""}><th scope="row">{esc(n)}</th><td><span class="b" style="width:{100 * v / top:.1f}%"></span></td><td class="v">{fmt(v)}</td></tr>' for i, (n, v) in enumerate(rows))

CAUSE = {'world': 'Work abroad', 'public': 'Rights, communities, science', 'arts': 'Arts and museums', 'funds': 'Other funds', 'religion': 'Religion', 'human': 'Food, housing and other help', 'education': 'Schools and colleges', 'nature': 'Nature and animals', 'unknown': 'Cause not known', 'health': 'Health'}
def cause_chart():
    rows = [(CAUSE[r['cause']], (float(r['government_2025']) - float(r['government_2024'])) / 1e9, (float(r['foundations_2025']) - float(r['foundations_2024'])) / 1e9) for r in read('causes')]
    rows.sort(key=lambda r: (r[0] == CAUSE['unknown'], r[1])); top = max(abs(v) for r in rows for v in r[1:]) * 1.02
    b = lambda v, c: f'<b class="{c} {"up" if v > 0 else "down"}" style="width:{50 * abs(v) / top:.1f}%"></b>'; say = lambda v: signed(v, 2)
    return ('<table class="dv"><thead><tr><th></th><td></td><th class="v" scope="col"><i class="gov"></i>Governments</th><th class="v" scope="col"><i class="fou"></i>Foundations</th></tr></thead><tbody>'
            + ''.join(f'<tr><th scope="row">{n}</th><td class="plot">{b(g, "gov")}{b(f, "fou")}</td><td class="v">{say(g)}</td><td class="v">{say(f)}</td></tr>' for n, g, f in rows) + '</tbody></table>')

def ten():
    out = ''
    for r in read('aid_charities')[:10]: out += f'<tr><th scope="row">{esc(r["name"])}</th><td class="r">{mil(float(r["government_2024"]))}</td><td class="r">{mil(float(r["government_2025"]))}</td><td class="r red">{signed(float(r["change"]) / 1e6)}</td><td class="r">{mil(float(r["foundations_2024"]))}</td><td class="r">{mil(float(r["foundations_2025"]))}</td></tr>'
    return out

MONTH = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
def date(s): p = s.split('-'); return f"{MONTH[int(p[1])][:3]}{' ' + str(int(p[2])) + ',' if len(p) > 2 else ''} {p[0]}"

funds = read('funds_by_year'); last = funds[-1]; years = {int(r['year']): r for r in read('foundations_by_year')}; X = list(range(2012, 2026))
loss = AID['gov_2024'] - AID['gov_2025']; more_f = AID['f_2025'] - AID['f_2024']; more_all = AID['other_2025'] - AID['other_2024']; same = N['to_big_sponsors_same']; c = {r['cause']: r for r in read('causes')}
V = dict(
    aid_n=num(AID['n']), l_gov=mil(loss), l_gov_b=usd(loss), l_f=mil(more_f), l_else=mil(more_all - more_f), l_gap=mil(loss - more_all),
    source_rows=bars([('People', 394.2), ('Foundations', 117.15), ('Wills', 62.19), ('Companies', 43.67)], lambda v: f'{v:.1f}'),
    s_n=num(G['spring'][2]['n']), s_24=pct(G['spring'][0]['total']), s_25=pct(-G['spring'][1]['total']), s_26=pct(-G['spring'][2]['total']), ten_rows=ten(),
    f_pct=pct(100 * (F['after'] / F['before'] - 1)), f_n=num(F['n']), f_25=usd(F['after']), f_rise=usd(F['after'] - F['before']), f_median=pct(F['median']), f_median_b=pct(F0['median']), f_2025=usd(N['grants2025']),
    cause_chart=cause_chart(), g_n=num(G['all']['now']['n']), named_n=num(N['named_both']), d_rise=usd(same[1] - same[0]), o_rise=usd(float(c['funds']['foundations_2025']) - float(c['funds']['foundations_2024'])), w_rise=usd(float(c['world']['foundations_2025']) - float(c['world']['foundations_2024'])), w_away=usd(N['abroad_same'][1] - N['abroad_same'][0]),
    go_25=usd(N['governments_abroad'][1]), abroad_rows=bars([(r['name'], float(r['usd'])) for r in read('abroad')[:12]], mil),
    share100=pct(N['share100']), share1000=pct(N['share1000']), fnd_n=num(N['foundations2025']), med_word=WORD[N['medicine_in_top12']], med=usd(N['medicine2025']),
    d_got=usd(float(last['got'])), d_gave=usd(float(last['gave'])), d_held=usd(float(last['held'])), d_pay=f"{N['funds_payout']:.0f}%", assets=big(N['assets2025']), payout=pct(100 * N['grants2025'] / N['assets2025']),
    fund_rows=''.join(f'<tr><th scope="row">{r["year"]}</th><td class="r">{bil(float(r["got"]))}</td><td class="r">{bil(float(r["gave"]))}</td><td class="r">{bil(float(r["held"]))}</td><td class="r">{num(int(r["sponsors"]))}</td></tr>' for r in funds),
    sponsor_rows=''.join(f'<tr><th scope="row">{esc(r["name"])}</th><td class="r">{bil(float(r["got"]))}</td><td class="r">{bil(float(r["gave"]))}</td><td class="r">{bil(float(r["held"]))}</td></tr>' for r in read('fund_sponsors')[:10]),
    n_soi=f"{N['read']['extracts'] / 1e6:.1f} million", n_listed=f"{N['read']['listed'] / 1e6:.1f} million", n_lines=f"{N['read']['grants'] / 1e6:.1f} million", n_990=num(N['read']['charities']), found=pct(N['found']), by_words=pct(N['cause_by_words']), check24=pct(N['efile_vs_irs']['2024']),
    all_total=pct(-G['all']['now']['total']), buffett_six=usd(N['buffett_six']), buffett_24=usd(N['buffett'][0]), buffett_25=usd(N['buffett'][1]), gates_25=usd(N['gates'][1]), gates_rise=pct(100 * (N['gates'][1] / N['gates'][0] - 1)), rest_fifth=pct(G['rest']['now']['fifth']), rest_fifth_b=pct(G['rest']['before']['fifth']),
    charts_json=json.dumps(dict(years=dict(x=X, gave=[round(float(years[y]['grants']) / 1e9, 2) if y in years else None for y in X]), funds=dict(x=[int(r['year']) for r in funds], **{k: [round(float(r[k]) / 1e9, 2) for r in funds] for k in ('got', 'gave', 'held')}))),
)
for p, k in (('a', 'aid'), ('r', 'rest')):
    for s, w in (('_b', 'before'), ('', 'now')): q = G[k][w]; V.update({f'{p}_total{s}': change(q['total']), f'{p}_median{s}': change(q['median']), f'{p}_fifth{s}': pct(q['fifth']), f'{p}_n{s}': num(q['n'])})
fill = lambda t: re.sub(r'\{\{(\w+)\}\}', lambda m: V[m[1]], t)
V['news_rows'] = ''.join(f'<tr><td>{date(r["date"])}</td><td>{fill(esc(r["says"]))} <a class="by" href="{esc(r["url"])}">{esc(r["source"])}</a></td><td><span class="tell">Returns: </span>{fill(esc(r["returns"]))}</td></tr>' for r in json.load(open(f'{DATA}/news.json')))
V['study_rows'] = ''.join(f'<tr><td>{esc(r["years"])}</td><td>{esc(r["gift"])}</td><td>{esc(r["result"])} <a class="by" href="{esc(r["url"])}">{esc(r["study"])}</a></td></tr>' for r in json.load(open(f'{DATA}/studies.json')))
V['first_rows'] = subprocess.run(['node', '-e', f"const r=require('{ROOT}/src/rows.js');process.stdout.write(r.table('givers',require('{DATA}/givers.json').slice(0,10),3))"], capture_output=True, text=True, check=True).stdout

if __name__ == '__main__':
    page = fill(open(f'{ROOT}/src/page.html').read()); assert '{{' not in page
    open(f'{ROOT}/index.html', 'w').write(page); print('index.html', len(page) // 1024, 'KB')
    for k in ('aid_n', 'l_gov', 'l_f', 'l_else', 'l_gap', 'f_pct', 'f_n', 'f_25', 'f_rise', 'd_rise', 'w_rise', 'w_away', 'go_25', 'payout', 'assets', 'd_held'): print(k, V[k])
