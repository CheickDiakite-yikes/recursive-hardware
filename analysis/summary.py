import csv,math,json,statistics
from audit import reconstruct,check,E,K,A,read,require,Path,lines
def summarize():
    hw,rows,ledger=reconstruct()
    entries=[]
    for r in rows:
        if r['study']!='adaptive':continue
        name=r['case']
        ev,_,_=check(A/name,'fixed_on',True,r['parent'])
        item=dict(case=name,staged=r['on'],fixed6=r['fixed'],predict_only=r['predict'])
        for m in [5,7]:
            answers,_,mt=check(E/'reclock01'/(name+'_'+str(m)),'run',True,m)
            require(ev==answers,'fixed comparator drift')
            item['fixed'+str(m)]=mt[0]
        for k,m in [('staged',r['parent']),('fixed5',5),('fixed6',6),('fixed7',7)]:
            item[k+'_us']=item[k]/hw[m]['mhz_median']
        entries.append(item)
    with open('analysis/fixed.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(entries[0]));w.writeheader();w.writerows(entries)
    result={'totals':{k:sum(x[k] for x in entries) for k in entries[0] if k!='case'}}
    for label,group in [('first',rows[0:6:2]),('later',rows[1:6:2]),('adaptive',[r for r in rows[6:] if r['case'].endswith('g1')]),
                        ('admitted_later',[r for r in rows[6:] if r['case'].endswith('g2') and r['parent']==5])]:
        result[label]=dict(n=len(group),both_failed=sum(not max(r['success_off'],r['success_on']) for r in group),
                           ties=sum(r['effect']==0 for r in group),mean=statistics.mean(r['effect'] for r in group),
                           **{side:sum(r['success_'+side] for r in group) for side in ['on','off']})
    result['native_ns']=statistics.median(int(l.split()[0])/10000 for l in (K/'native.out').read_text().splitlines())
    costs={r['stage']:r['wall_s'] for r in ledger if r['run']=='pilot01/core5/attempt0'}
    setup=sum(t for k,t in costs.items() if k!='verilate')
    saving=(hw[1]['adaptive']-hw[5]['adaptive'])/25e6
    result.update(setup_s=setup,components=costs,per_suite_s=saving,peak_subprocess=max(r['rss'] for r in ledger),
                  uses={str(delay):math.ceil((setup+delay)/saving) for delay in [0,.1,1,10]})
    Path('analysis/summary.json').write_text(json.dumps(result,indent=2)+'\n')
    return result,hw,rows,entries
if __name__=='__main__':print(summarize()[0])
