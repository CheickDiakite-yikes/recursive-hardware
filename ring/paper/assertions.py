"""Fail a report rebuild if a quantitative statement and its evidence no longer agree."""
import csv,hashlib,json,math
from pathlib import Path
from statistics import mean
from ring.results.archive import Archive,load,sha,require
from ring.demo.build import cases,select
from ring.packed.tasks import schedules
from ring.rules.oracle import TEACHERS,teacher

def records(key):
    return list(csv.DictReader(Path('ring/tables/'+key+'.csv').open()))

def check():
    a=Archive('ring/evidence/study.zip')
    s=load('ring/tables/summary.json')
    p=s['primary']
    rows=[x for x in a.rows if x['stage']==1]
    require(sha('ring/protocol/freeze.json')=='6968e1f355b309782c2978821e5e85aa14fce21b7e59c546e3ccc6f68c816b71','registered input digest')
    require(len(rows)==96 and a.cfg['budgets']==[4000000,500000,700000] and a.cfg['draws']==20000 and
            a.cfg['depths']==[13,4,4] and a.cfg['validation_depths']==[3,5] and a.cfg['transfer_depth']==7,'schedule')
    require(len(TEACHERS)==216 and len({teacher(i,1)[0] for i in a.cfg['exclude_pilot']})==8,'population')
    require(len(a.rows)==288 and s['tasks']==1152 and s['host_counts']['pnr']==867,'accounting')
    require(p['ci'][0]>a.cfg['practical']==.04 and p['wins']==84 and p['ties']==12,'interpretation')
    require(p['eligible']==91 and s['primary_both_reject']==5 and s['primary_both_late']==7,'ties')
    require(all(v['cycles_on']<v['cycles_off'] for v in rows),'equal work')
    good,bad=select(cases(a))
    require(good['seed']==10012 and a.get('p10012/g1/search/fork/timed_off.json')['candidates']==221,'crossing')
    require(bad['seed']==10008 and schedules(a.cfg)[10008][:2]==[126,32] and bad['loss']==104,'rejection')
    require({k for k,v in enumerate(a.get('p10008/g1/search/oracle.json')['scores']) if v==104}==
             {0,4,32,223,251,255},'adverse rivals')
    alias=records('alias')
    require(len(alias)==96 and all(r['same_class']=='True' and (int(r['n_aliases'])==0)==(r['admitted']=='True') for r in alias),'identification')
    require(s['chains']['n']==88 and s['chains']['all_fixed']['bank_faster']==264,'fixed dominance')
    require(s['routes']['bank']['cells_max']==2398 and s['all_fit_bank'],'bank limit')
    require(s['deployment']['bank_setup_s']<s['deployment']['setup_total_s'] and
            s['deployment']['bank_at25_s']<s['deployment']['on_at25_s'],'deployment statement')
    receipt=load('ring/evidence/rebuilt.json')
    require(receipt['archive']==s['sha'] and {x['seed'] for x in receipt['hardware']}==
        {10012}|{x['seed'] for x in rows if not x['eligible']},'reproduction subset')
    require(sum(x['matching_placements'] for x in receipt['hardware'])==90 and
        sum(x['matching_rows'] for x in receipt['hardware'])==18 and
        sum(len(x['files']) for x in receipt['hardware'])==1026,'rebuild totals')
    for r in receipt['hardware']:
        for key,digest in r['files'].items():
            k=next(k for k in a.keys if key.startswith(k+'/'))
            require(a.get(k+'/done.json')['files'][key[len(k)+1:]]==digest,'rebuild digest')
    delay=load('ring/tables/delay.json')
    require(delay['measured']==768 and delay['max_error']==delay['max_op_error']==0,'delay prediction')
    f={int(r['width']):r for r in records('folded')}
    require(len(f)==6 and int(f[4]['TRELLIS_COMB'])==2178 and f[4]['wins']=='264' and f[1]['wins']=='0','folding')
    require(all(i['DP16KD']=='16' and i['MULT18X18D']==i['ALU54B']=='0' and i['fits']=='True' for i in f.values()),'folded caps')
    require(int(f[2]['TRELLIS_COMB'])>2178 and int(f[2]['fixed'])>int(f[4]['fixed']),'width 2')
    require(load('ring/tables/compiler.json')['selected']=='unrolled-swar','compiler selection')
    dev=load('ring/evidence/development.json')['summary']
    require(dev['totals']['swar-screen']['off']==4159844 and dev['totals']['swar']['off']==5475550,'development')
    cover=load('ring/evidence/cover.json')['single']
    require(cover['4']['unique']==230 and max(map(len,cover['4']['collisions']))==17 and
            all(cover[str(i)]['unique']<256 for i in range(2,13)) and cover['13']['unique']==256
            and cover['13']['minimum']['k']==4 and cover['13']['minimum']['first']==[0,11,85,127],'cover')
    suffix=load('ring/evidence/suffix.json')['study_population']
    paths=load('ring/evidence/paths.json')['study']
    require(suffix==dict(total=44720,unique_possible=41312,bayes_possible=42759),'endpoint')
    require(paths['singletons']==[29885,42463,43215,43381,43523] and
            paths['restricted_classes']==[37151,43457,43799,43897,43957],'trajectory')
    print('Checked headline, calibration, adverse case, study scope, fixed and transfer counts, and finite results.')
if __name__=='__main__':check()
