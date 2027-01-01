# Who gives in America

Giving hit a record in 2025 while the government cancelled grants to charities. I went through the tax returns to see who gives, where it goes, and if the givers filled the hole. The page is at https://akbknight.github.io/who-gives/

## What came out

- 393 American charities that work abroad got $2.12 billion less from governments in 2025. Foundations gave them $50 million more, everybody else $555 million more. $1.52 billion is still missing.
- The other 34,529 charities don't show it yet: 0.2% more from governments, after 2.6% more the year before.
- Private foundations gave 16.5% more. More of it went to other funds than to any cause.
- $364 billion sits in donor-advised funds, and no federal law says when it has to go out.

You can also look up 1,000 givers and 3,000 charities, see what studies say about eight gifts, and read twelve pieces of news held against the returns.

## Where the numbers come from

All of it is public, from the IRS:

| What | How much | From |
| --- | ---: | --- |
| Yearly tables of Forms 990, 990-EZ and 990-PF, 2012 to 2025 | 8,620,632 returns | [irs.gov](https://www.irs.gov/statistics/soi-tax-stats-annual-extract-of-tax-exempt-organization-financial-data) |
| List of all e-filed returns | 7,839,621 returns | [GivingTuesday's 990 data lake](https://990data.givingtuesday.org/) |
| Returns of private foundations for 2023 to 2025 | 374,621 returns | the same, and irs.gov for the ones it lacks |
| Their grants for 2024 and 2025 | 3,283,333 lines | the same |
| Government line of charities with more than $1 million in revenue, 2023 to 2026 | 331,798 returns | the same |
| Sponsors of donor-advised funds | 40,431 returns | the same |
| List of nonprofits with name, state and cause | | [irs.gov](https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf) |

Everything that was online on December 18, 2026 is in.

## Run it

The page needs nothing but a browser. To change a text or a number on it, edit `src/page.html` or a file in `data/` and run

```
python3 code/build.py
python3 -m pytest -q
```

To read everything again you need about 15 GB of disk, pandas, and a few hours, because it downloads 750,000 returns:

```
sh code/get.sh                                                            # yearly tables and the list of nonprofits
python3 code/extracts.py                                                  # the tables in one file
python3 code/index.py                                                     # the list of all e-filed returns
python3 code/census.py 2023 2024 2025 && python3 code/gap.py              # every private foundation
python3 code/grants.py 2024 2025                                          # every grant they made
python3 code/jobs.py                                                      # which charities to read
for j in pairs years daf; do python3 code/returns990.py raw/jobs_$j.tsv raw/${j}_lines.tsv.gz; done
python3 code/names.py                                                     # a phone book of all nonprofits
python3 code/where.py 2024 && python3 code/where.py 2025                  # who got each grant, and for which cause
python3 code/daf.py && python3 code/gov.py                                # donor-advised funds and government money
python3 code/site.py && python3 code/build.py                             # the files in data/ and the page
```

## What to keep in mind

- Only charities that filed for both years are compared. Ones that closed or file late are missing, so the real loss is probably bigger.
- "Governments" are federal, state, local and foreign ones together. The return doesn't split them.
- Foundations write the names of receivers by hand. I matched 79.1% of the dollars that stayed in the US. A charity can have got more than the page says.
- Seven of the twelve biggest "givers" are drug makers' programs that hand out their own medicine. They aren't in any sum.
- Foundations that put their list of grants in an attachment aren't in the comparison by cause.
- People who got a grant are never named. They're in the sums only.
- A big number here is not an accusation. A return can look odd for a good reason.

## How it was made

I built it with Claude, an AI model. Programs read the returns, and the tests count the page's numbers again from the files in `data/`. The ten charities named for their losses were checked against their own returns one by one. If you find a mistake, write me: ak8335a@american.edu
