"""python3 -m pytest -q. Counts the page's numbers again from the files in data/, and checks the words that stand for a number."""
import csv, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f'{ROOT}/code')
import build
from nice import nice
PAGE = open(f'{ROOT}/index.html').read(); TEXT = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[^>]*>.*?</\1>', '', PAGE, flags=re.S))).replace('&minus;', '-')
J = lambda f: json.load(open(f'{ROOT}/data/{f}.json')); rows = lambda f: list(csv.DictReader(open(f'{ROOT}/data/{f}.csv'))); N = J('numbers'); total = lambda f, c: sum(float(r[c] or 0) for r in rows(f))

def test_page_is_the_one_the_script_writes():
    assert build.fill(open(f'{ROOT}/src/page.html').read()) == PAGE

def test_charities_abroad_add_up():
    a = N['aid']
    assert len(rows('aid_charities')) == a['n'] == 393
    for c, k in (('government_2024', 'gov_2024'), ('government_2025', 'gov_2025'), ('foundations_2024', 'f_2024'), ('foundations_2025', 'f_2025'), ('other_gifts_2024', 'other_2024'), ('other_gifts_2025', 'other_2025')): assert abs(total('aid_charities', c) - a[k]) < 1
    lost, f, rest, gap = (int(build.V[k].replace(',', '')) for k in ('l_gov', 'l_f', 'l_else', 'l_gap')); assert lost - f - rest == gap      # the sum on top of the page works out with the rounded numbers

def test_the_ten_are_the_ten():
    r = rows('aid_charities'); change = [float(x['change']) for x in r]; assert change == sorted(change)
    assert all(abs(float(x['government_2025']) - float(x['government_2024']) - float(x['change'])) < 1 for x in r)
    fifth = 100 * sum(float(x['government_2025']) <= .8 * float(x['government_2024']) for x in r) / len(r); assert abs(fifth - N['gov']['aid']['now']['fifth']) < .01

def test_causes_add_up():
    for a, k in (('foundations_2024', 0), ('foundations_2025', 1)): assert abs(total('causes', a) - N['named_same'][k]) < 10
    assert abs(total('causes', 'government_2025') - N['gov']['all']['now']['y']) < 1 and sum(int(r['charities']) for r in rows('causes')) == N['gov']['all']['now']['n']
    rise = {r['cause']: float(r['foundations_2025']) - float(r['foundations_2024']) for r in rows('causes')}; assert max(rise, key=rise.get) == 'funds'

def test_words_that_stand_for_numbers():
    f, f0 = N['f2025'], N['f2024']; g = N['governments_abroad']; d = rows('funds_by_year')
    assert 'Almost two of three dollars' in TEXT and .6 < 394.2 / 617.2 < .667
    assert 'more than a third of the rise' in TEXT and 1 / 3 < f['top10'] / (f['after'] - f['before']) < .4
    assert 'twice as much as in 2024' in TEXT and 1.9 < g[1] / g[0] < 2.15
    assert 'Nine of ten of these dollars' in TEXT and .88 < N['buffett'][1] / g[1] < .92
    assert 'One in four made no grant' in TEXT and 24 < N['none2025'] < 26
    assert 'own five times as much' in TEXT and 4.8 < N['assets2025'] / float(d[-1]['held']) < 5.5
    assert 'more than twice as much as in 2020' in TEXT and float(d[-1]['held']) / float(d[0]['held']) > 2
    b, n = N['gov']['rest']['before'], N['gov']['rest']['now']; assert 'About one in three charities' in TEXT and 30 < n['fifth'] < b['fifth'] < 35
    assert 'For those that work abroad it was more than half' in TEXT and N['gov']['aid']['now']['fifth'] > 50
    assert f['median'] > f0['median'] > 0

def test_lists():
    g, r = J('givers'), J('receivers'); assert len(g) == 1000 and len(r) == 3000
    assert [x[4] for x in g] == sorted((x[4] for x in g), reverse=True) and [x[4] for x in r] == sorted((x[4] for x in r), reverse=True)
    assert abs(100 * sum(x[4] for x in g) / N['grants2025'] - N['share1000']) < .1
    assert 1386346962 == max(int(x['usd']) for x in rows('abroad')) and abs(total('abroad', 'usd') - N['abroad2025']) < 1

def test_sponsors():
    s = rows('fund_sponsors'); held = [float(x['held']) for x in s]; assert held == sorted(held, reverse=True) and len(s) == 40
    assert sum(held) < float(rows('funds_by_year')[-1]['held'])

def test_no_people():
    """Grants to people are a sum. Nobody who got one is named."""
    for f in ('givers', 'receivers'): assert 'A PERSON' not in json.dumps(J(f)).upper()
    assert not re.search(r'\b\d{3}-\d{2}-\d{4}\b|\bX{3}-X{2}', json.dumps(J('givers')) + json.dumps(J('receivers')) + PAGE)

def test_news_and_studies_have_a_source():
    for r in J('news'): assert r['url'].startswith('https://') and r['source'] and r['says'] and r['returns'] and re.fullmatch(r'20\d\d-\d\d(-\d\d)?', r['date'])
    for r in J('studies'): assert r['url'].startswith('https://') and r['study'] and r['result']
    assert [r['date'] for r in J('news')] == sorted((r['date'] for r in J('news')), reverse=True)

def test_names():
    for a, b in (('THE ROBERT WOOD JOHNSON FOUNDATION INC', 'Robert Wood Johnson Foundation'), ('JOHN A HARTFORD FOUNDATION INC', 'John A Hartford Foundation'), ('FOUNDATION FOR A JUST SOCIETY', 'Foundation for a Just Society'), ('CVS FOUNDATION', 'CVS Foundation'), ('R C KEMPER JR CHARITABLE TRUST 10023600', 'R C Kemper Jr Charitable Trust'), ("ST JUDE CHILDRENS RESEARCH HOSPITAL INC", "St Jude Children's Research Hospital")): assert nice(a) == b

def test_money_in_the_lookup():
    say = subprocess.run(['node', '-e', f"const r=require('{ROOT}/src/rows.js');console.log([6653082848,373317995,12034000,1500000,850000,null].map(r.usd).join('|'))"], capture_output=True, text=True, check=True).stdout.strip()
    assert say == '$6.65 billion|$373 million|$12.0 million|$1.50 million|$850,000|no return'
