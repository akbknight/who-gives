"""Reads chosen lines of full Form 990 returns straight from the IRS e-file copies. Usage: python3 code/returns990.py <jobs.tsv> <out.tsv.gz>; a job is EIN, period end, object id."""
import concurrent.futures as cf, gzip, os, re, sys, time, urllib.error, urllib.request
LAKE='https://gt990datalake-rawdata.s3.amazonaws.com/EfileData/XmlFiles/'; UA={'User-Agent':'who-gives/0.1 (+https://github.com/akbknight/who-gives)'}
F=['TaxPeriodBeginDt','TaxPeriodEndDt','CYTotalRevenueAmt','CYTotalExpensesAmt','TotalContributionsAmt','GovernmentGrantsAmt','RelatedOrganizationsAmt','AllOtherContributionsAmt','CYProgramServiceRevenueAmt','CYGrantsAndSimilarPaidAmt','CYSalariesCompEmpBnftPaidAmt','TotalEmployeeCnt','NetAssetsOrFundBalancesEOYAmt','DonorAdvisedFundsHeldCnt','DonorAdvisedFundsContriAmt','DonorAdvisedFundsGrantsAmt','DonorAdvisedFundsVlEOYAmt']
R=[re.compile(rb'<(?:\w+:)?'+f.encode()+rb'(?: [^>]*)?>([^<]*)<') for f in F]
def one(job):
    ein,end,obj=job
    for k in range(5):
        try:
            x=urllib.request.urlopen(urllib.request.Request(f'{LAKE}{obj}_public.xml',headers=UA),timeout=90).read()
            return '\t'.join([ein,end]+[(m[1].decode().strip() if (m:=r.search(x)) else '') for r in R])
        except urllib.error.HTTPError as e:
            if e.code in (403,404): return None
        except Exception: pass
        time.sleep(.5+k)
    return None
def batch(jobs):
    with cf.ThreadPoolExecutor(32) as pool: got=list(pool.map(one,jobs))
    return [g for g in got if g], sum(g is None for g in got), len(jobs)
if __name__=='__main__':
    J=[l.rstrip('\n').split('\t') for l in open(sys.argv[1])]; P=[J[i:i+400] for i in range(0,len(J),400)]; t=time.time(); done=lost=0; print(len(J),'returns to read',flush=True)
    with gzip.open(sys.argv[2],'wt',compresslevel=3) as f, cf.ProcessPoolExecutor(os.cpu_count()) as pool:
        f.write('\t'.join(['ein','end']+F)+'\n')
        for out,bad,n in pool.map(batch,P):
            f.writelines(x+'\n' for x in out); done+=n; lost+=bad
            if done%20000<400: print(done,'lost',lost,round(time.time()-t),'s',flush=True)
    print('finished',done,'lost',lost,round(time.time()-t),'s',flush=True)
