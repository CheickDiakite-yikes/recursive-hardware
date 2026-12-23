"""Check the delivered PDF with Poppler, without importing any rendering code."""
from fractions import Fraction
import json
from math import ceil
from pathlib import Path
from zipfile import ZipFile
import re
import subprocess
from tools.record import require
from .evidence import read, REPORTS
from .figure import measurements

PDF = 'output/pdf/successor-full.pdf'


def printed():
    raw = subprocess.check_output(['pdftotext', '-layout', PDF, '-'],timeout=20).decode()
    pages = [' '.join(p.split()) for p in raw.split('\f') if p.strip()]
    require(len(pages)==44, 'page count')
    for i,p in enumerate(pages,1):
        require(p.endswith(f'{i:02} / 44') and '�' not in p and len(p)>290,
                f'page numbering or text on {i}')
    return pages


def populations(r):
    """On-time programmable successes and three accepted stages have different membership."""
    on_time = {p['seed'] for p in r['pairs'] if p['eligible'] and p['bank'] <= r['budget']}
    chains, timely, clock_only = set(), set(), set()
    with ZipFile('ring/evidence/study.zip') as archive:
        for row in r['pairs']:
            seed = row['seed']
            entries = [json.loads(archive.read(f'p{seed}/g{g}/admission.json')) for g in range(3)]
            require((seed in on_time) == entries[1]['bank_success'], 'deadline population')
            if all(x['eligible'] for x in entries):
                chains.add(seed)
            if all(x['success_on'] for x in entries):
                timely.add(seed)
            if row['on'] <= r['budget'] < row['off'] and not row['eligible']:
                clock_only.add(seed)
    require((len(chains),len(on_time),len(timely)) == (88,88,81) and
            on_time-chains == {10018,10020,10073} and chains-on_time == {10022,10054,10071}
            and clock_only=={10086},'misleading population')
    return len(chains & on_time)


def expected():
    d=read()
    s=d['search']
    c=d['circuits']
    r=s['ring']
    a=r['fork']
    m=d['moves']
    ep=c['edgepulse']
    k='optical'
    plans=json.loads(Path('flagship/schedules.json').read_bytes())['cases']
    q=plans[k]
    bills=q['routes'][0]
    deploy=r['deployment']
    pre=json.loads(Path('drift/tables/early.json').read_bytes())['uci']
    require(pre['changed']==9 and pre['n']==36,'changed handwriting')
    require(all(z['continuous']['ticks_saved']==34164 for z in plans.values()),'continuity')
    def n(v):
        return f'{v:,}'
    f,off,bank=[n(a[key]) for key in ('on','off','bank')]
    pct=f"{100*r['mean']:.2f}%"
    ci=[f'{v*100:.2f}%' for v in r['ci']]
    b0=m['bar']
    cases=('optical','semeion')
    vals={
        1:[f,off,bank,n(r['budget']),'own successor?'],
        2:[pct,*[str(r['successes'][key]) for key in ('on','off','bank')]],
        3:[n(a['issued']),f,off,*map(n,a['validation']),str(a['timed_candidates'][1])],
        4:[*ci,pct,n(r['adverse']['on']),'82 Both qualified','2 Only the circuit',
           '7 Both too late','5 Rejected'],
        5:[n(d['supplement']['peak'])+' more','322,000','91 searches', '88 successes'],
        6:[n(s[g][k]) for g,v in (('self','post_hoc_fixed'),('frontier','joint'),
                                  ('shared','one_search')) for k in ('staged',v)],
        7:[n(c['six']['legal_settings']),f"{c['six']['penalty_s']:.2f}",'26 timing checks',
           *map(n,d['clock_example']['right'])],
        8:[f"{c['pulse']['exact_pixels']} chosen squares",'Reads 1','Reads 8','six differences'],
        9:[n(ep[k]['timing']['savings'][0]),n(ep[k]['timing']['issues']),
           n(ep[k]['timing']['paired_step'])+' ticks',n(ep[k]['timing']['step'])+' ticks'],
        10:[' '.join(f"{ep[name]['cost'][t]:.2f}" for t in ('repeated_s','once_s','lead_s'))
            for name in cases],
        11:[*map(lambda w:n(w['ticks']),q['windows'].values()),n(q['plans']['2']['ticks']),
            n(q['plans']['2']['ticks']-8193),'8,193','158'],
        12:[n(bills['arrival']['123']['ticks_saved']),f"{sum(bills['prefix_s'][1:4]):.2f}",
            f"{bills['arrival']['123']['ticks_saved']/25000:.1f} milliseconds"],
        13:[*[n(int(a['fee'])) for a in q['uniform_price'][1:3]],
            n(int(q['uniform_price'][3]['fee'])),f"{bills['prefix_s'][2]:.2f} seconds",
            '21 ticks','15 ticks'],
        14:[n(plans[key]['routes'][0]['extra_batches_to_tie_or_beat']['2']) for key in cases],
        16:[n(m['toy']['boxes']),*[n(x['cost'])+' presses' for x in m['toy']['direct']]],
        17:[n(m['support']['k']),n(m['support']['loss_at_least'])+' extra presses'],
        18:[' '.join(map(n,[m[key]['start'],*m[key]['peaks'],m[key]['end']]))
            for key in ('seven','eight')],
        19:[n(m['census']['cases']),n(m['census']['need_spare'])+' One spare',
            *map(n,b0['frame_bits']),*map(n,b0['simulated_ticks_37_cases'].values())],
        20:[*m['turn']['interval'],n(m['turn']['before']),n(m['turn']['after']),
            str(m['turn']['gap'])+' presses','60.5%'],
        21:['at least two successive changes','delivered more correct work'],
        22:['20,000','2,400','650','25 MHz','5%'],
        23:[n(q['continuous']['ticks_saved']),'8,193','100 MB'],
        24:[n(r['chains']['g3_saved']),n(r['chains']['bank_wins']),str(populations(r)),
            f"{deploy['setup_s']:.2f}",n(ceil(deploy['setup_s']/deploy['saving_per_round_s']))],
        26:['Cheng et al.','CHIPS','Huynh and Mitra','Ohsaka and Matsuoka','Lim et al.'],
        27:[f"{sum(g['pages'] for g in d['reports'].values())} pages", '693', 'Pulse II',
            'The eighth stamp'],
        28:['no independent peer review','make successor-paper','4.4.10','CC BY 4.0']
    }
    for key in ['none','1','2','3','12','13','23','123']:
        row=['None' if key=='none' else ', '.join(key)]
        for name in cases:
            z=plans[name]
            row.extend([n(z['plans'][key]['ticks']),f"{z['routes'][0]['totals_s'][key]:.2f}"])
        vals[12].append(' '.join(row))
    for a in d['supplement']['area'].values():
        vals[22].append(f"{n(a['cells'])} {a['ff']} {a['mhz']:.1f}")
    for v in (ep[k]['quality'],ep[k]['quality']['validation'],ep['semeion']['quality']):
        vals[23].append(' '.join(n(v[t]) for t in ('n','before','after','gain','loss')))
    x=json.loads(Path('crossing/all_paths.json').read_bytes())
    risk,=[z for z in x['risk'] if z['n']==16]
    vals[20] += [str(round(abs(Fraction(risk[q])-Fraction(x['blind']))))+' '+('extra ' if q=='reversal' else '')+'presses'
                 for q in ('matched','reversal')]
    vol=json.loads(Path('flagship/service.json').read_bytes())['cases']
    demo=vol['optical']
    cold=demo['layouts'][0]['cold']
    vals[15]=[n(cold['first_equal_batches_per_gap_for_programmable'])+' extra batches']
    for key in ['continuous','2','123','programmable']:
        vals[15].append(f"{cold['totals_s'][key]:.2f} "+' '.join(map(n,demo['service_ticks'][key])))
    repeat=vol['semeion']['layouts'][2]['repeat']
    require(sum(row['repeat']['flips'] for h in vol.values() for row in h['layouts'])==9,
            'changed repeat')
    vals[25]=[f"{repeat['compile_change_s']:.3f} seconds",'nine of 63','4,050 EXTRA BATCHES']
    for key in ['continuous','2','programmable']:
        vals[25].append(f"{repeat['matched_s'][key]:.3f} {repeat['asymmetric_s'][key]:.3f}")
    # New edition. These checks supplement the original experiment checks above.
    def record(file):
        return json.loads(Path(file).read_bytes())
    h=record('flagship/handwriting.json')
    opt=h['optical']
    first=opt['pulse1']['test']
    example=opt['example']
    support=opt['support']
    require(not example['in_training'] and example['label']==example['exact']==8
            and example['tied']==[1,4,8] and example['distance']==6, 'illustrated eight')
    require(not h['pulse2_gate'] and all(ep[case]['quality']['n']==h[case]['pulse2']['test']['n']
            for case in cases),'accuracy gate')
    vals[8] += [n(first[key]) for key in ('n','before','after')]
    vals[8] += [n(support[key]) for key in ('kept_constant','dropped_varying','constant','varying')]
    vals[9] += ['failed', '128', 'Optical Digits', 'Semeion']
    vals[10] += ['41 outputs','117 later',f"{1000*ep[k]['cost']['serial_s']:.0f} milliseconds"]
    twins=record('rewire/attack.json')['twins']
    require(len(twins)==32 and all(a['first_earlier']==[[216,0],[24,0]] for a in twins),
            'timing counterexample')
    vals[7] += [str(len(twins))+' pairs']
    vals[8] += ['128 new practice drawings', '1, 4 and 8', 'preserves every answer']
    vals[15] += list(map(n,measurements()['optical-1']['best']))
    vals[15] += ['list of missing rules','all nine batches','reading alone']
    groups=[x['primary'] for x in record('bridge/counts.json')['designs'].values()]
    require(len(groups)==20 and not any(x['positive_barriers'] for x in groups),
            'original four-slot results')
    vals[19] += [n(m['census']['improvable']),str(m['census']['distant_optima'])+' cases',
                 n(sum(x['blocks'] for x in groups)), str(sum(count for _,count in m['bar']['words']))]
    reader=record('bridge/readers.json')
    for key,change in [('TRELLIS_COMB',18),('TRELLIS_FF',1)]:
        diff={b[key]-a[key] for a,b in zip(reader['four'],reader['five'],strict=True)}
        require(diff=={change},'spare-slot cost')
    vals[19] += ['18 more logic cells','one more register']
    vals[20] += [n(m['turn']['expected']),'90%','10%']
    vals[22] += ['512','2,048','256']
    vals[23] += [n(d['programmable_cells']),str(opt['overlap']['all']), '70 sets']
    vals[23] += [n(opt['pulse2']['unseen'][key]) for key in ('n','before','after','gain','loss')]
    vals[23] += [n(h[c]['pulse2'][v]['pooled']) for c,v in [(k,'validation'),(k,'test'),('semeion','test')]]
    deltas=record('flagship/matched/results.json')['comparisons']
    methods=[deltas[key]['serial_minus_wired'] for key in ('pack4','pack24','direct')]
    require(all(len(xs)==9 and len(set(xs))==1 for xs in methods),'inconsistent timing swing')
    vals[24] += [n(abs(xs[0])) for xs in methods]+[n(methods[0][0]-methods[1][0])]
    margins=[v['margin_s'] for case in vol.values() for row in case['layouts']
             for v in row['repeat']['proofs'].values()]
    require(len(margins)==63 and min(margins)>0,'second timing')
    vals[25] += [f'{min(margins):.3f} seconds','original programs','the new code']
    vals[26] += ['Wilson','Smallwood and Sondik','Censor-Hillel','Purohit']
    # Keep the earlier study numbers above tied to their original release.
    # Map them to the new pages and require evidence for each inserted page.
    pages = {k+(k>=3)+5*(k>=16)+(k>=18)+(k>=22):v for k,v in vals.items()}
    from .certificate import verify as verify_graph
    from journal.verify import data as verify_journal
    from ring.rules.oracle import cellword
    from statistics import median
    verify_journal()
    require(cellword(216, 0b11)&1, "lamp pattern 011")
    pages[3]=['simulated processor'.upper(), 'THE MAC', '0, 1, 1', 'Rule 216', '256 possible rules']
    pages[10].extend([str(opt['pulse2']['test']['gain'])+' Optical', str(opt['pulse2']['test']['loss'])+' new'])
    pages[17]=['34 different schedules','Pen Digits','32 drawings','128 labeled','choose four rules']
    panels=record('journal/comparison.json')['cases']
    tables=panels['pen_optical']['scenarios']
    require(len(panels['pen_optical']['plans'])==34,'missing schedule')
    saved=record('journal/decision.json')['savings']['pen_optical']
    require(saved==[66662]*3,'wrong savings')
    pages[18]=[n(saved[0]), f'{saved[0]/25000:.2f} milliseconds','390 simulation runs',
               *[f'{median(b["costs"][path]["total_s"] for b in tables[mode]):.3f} s'
                 for mode in ['cold','ready'] for path in ['0000','PPPP','0123']],
               *[n(sum(panels['pen_optical']['plans'][path]['ticks'].values())) for path in ['PPPP','0123']]]
    old=record('journal/intervals.json')['common']
    revised=record('journal/robust.json')['cold_longer']
    require(all(revised[k]==old[k]+3 for k in ['first','last']), 'price boundary')
    bill=tables['cold'][0]['costs']
    pages[19]=[n(old['first']),n(old['last']),'100,000 batches',
               *[n(round(bill[k]['extra_us'][1]*25)) for k in ('0022','PPPP')],
               *[f'{bill[k]["total_s"]+0.1*bill[k]["extra_us"][g]:.2f} s'
                 for g in (1,2) for k in ('0022','PPPP','0003')]]
    examples=record('journal/lookahead/results.json')['tests']
    pages[20]=['50,000','100,000','Keep it','Build first','Build first two','Build all three']
    for k,q0 in [('PP2P',[50000,100000,0]), ('P1P3',[50000,0,100000])]:
        require(examples[k]['q']==q0, 'delivery timing')
        pages[20].append(f"{examples[k]['tests']['overlap']['different_action_ns']//10**7/100:.2f} seconds")
    pages[21]=['8,193','17,000 extra','99.5%','5 to 32 seconds','Build now Build now','Keep it Build now']
    cert=verify_graph()
    pages[24]=[n(cert[k]) for k in ['k','goal','start','peak_loss_min','crossings_min']]
    pages[24].extend([n(cert['start']+cert['peak_loss_min']),'320 points','480 lines','lower bound',
                      '2,080 DIFFERENT WORDS','640 other words', '800 pairs', '767,999', '768,000', '12.8'])
    census=record('eighth/summary.json')
    cases32=sum(census['32/'+str(k)]['total']['blocks'] for k in (7,8))
    def obstacles(width):
        return {key for prefix,items in census.items() if prefix.startswith(width)
                for key,v in items.items() if key!='total' and v.get('one')}
    require(not obstacles('32') and obstacles('64')=={'log2','multiplier','sin'}, 'circuit blocks')
    pages[26]+=[n(cases32),'three designs','blocks of 64']
    pages[29]=['40 timed builds', '300,000', '89 practice', '87 with it off', '286,470', n(cert['proportional_start']-cert['proportional_goal']),
               'One Optical pair']
    # Keep the older studies' numbering intact above the insertion points.
    pages={k+3*(k>=22)+(k>=25):v for k,v in pages.items()}
    from bridge.cut_bound import verify as verify_cut
    from journal.returns import collect
    returns=collect()
    require(returns==record('journal/returns.json'),'schedule evidence drift')
    s=returns['summary']
    cut=verify_cut()
    gain=r['successes']['on']-r['successes']['off']
    pages[2]+=[f"{100*gain/len(r['pairs']):.2f} percentage points",'Pages 25 to 28']
    pages[22]=['50,000','100,000','200,000','Build now','Wait',
               *[f"{s[k]//1_000_000/1000:.3f}" for k in ('burst_build_ns','split_wait_ns')]]
    pages[23]=['13 plans','32 drawings','140,000','whole job','20 cost tables',
               *[n(s['guaranteed_build_from'][k])+' batches' for k in ('without','shared','each_gap')]]
    pages[24]=['17.54 ms',f"{s['surcharge_tie_ns']/1e9:.3f} s",'24,561','4.58','33.4']
    pages[28]=['320 points',str(cut['cut_min'])+' lines','480 presses',
               n(cut['single_loss_min']+1),n(cut['single_loss_min']),n(cut['proportional_loss_min'])]
    pages[33].append(n(cut['proportional_loss_min']))
    pages={k+4*(k>=25):v for k,v in pages.items()}
    from journal.windows.partial import verify as check_overlap
    partial=check_overlap()
    data=record('journal/windows/decision.json')
    runs=record('journal/windows/results.json')
    controls=record('journal/windows/pressure.json')
    new=data['new']
    example=new['rows']['A3-1']['temporary']
    rows=[item['ns'] for item in example]
    pages[25]=['50,000','100,000',*[f'{v/1e9:.3f}' for pair in rows for v in pair],
               *[f'{(rows[0][i]-rows[1][i])/1e9:.2f}' for i in (0,1)]]
    total=sum(len(rates) for series in runs['rates'].values() for rates in series)
    require(total==216 and new['summary']['temporary']['signs']=={'BWB':120},'frozen prediction')
    pages[26]=[str(total)+' whole-processor',n(len(runs['selection']['keep'])), '96 per set',
               *map(n,new['summary']['strict_range']),str(new['summary']['cases'])+' comparisons']
    common=controls['followup']['common']
    for panel in data.values():
        require(panel['summary']['all_changes']['signs']=={'WWWWB':len(panel['rows'])},'cap')
    pages[27]=['20 earlier and 120 new','23 of 24','99.5%', '5 to 32 seconds',
               f"{-common['failed']['A1-8']/1e6:.2f} milliseconds",
               f"{common['exact_pair']['B1-8'][0]/1e3:.2f} millionths"]
    zero,one,two=map(n,controls['previous']['swapped_cutoffs'])
    pages[23].append(f'{zero}, {one} and {two} batches')
    pages[27].append('22 of 24')
    from journal.windows.joint import collect as combined
    joint=combined()
    require(joint==record('journal/windows/joint.json'),'combined charges')
    pages[28]=[f"{100*float(Fraction(partial['first_fraction'])):.3f}%",'850,000 batches',
               '200 milliseconds','95%', '5%', '31.04 milliseconds','368.96 milliseconds',
               *[f"{abs(row[k])/1e6:,.2f}" for row in joint['new']['rows'] if row['percent'] in (100,95)
                 for k in ('margin_ns','with_200ms_ns')],
               *[f"{controls[k]['first_fee_ns']/1e6:.2f} milliseconds" for k in ('previous','followup')]]
    native=record('ring/tables/summary.json')['deployment']
    pages[40]+=[f"{native['native_total_s']*1000:.3f} milliseconds",
                f"{native['on_at25_s']:.3f} seconds"]
    pages[32]+=['136 selected points','at least 28','at least 56','42 on average']
    import csv
    with open('ring/tables/folded.csv') as f:
        small=next(row for row in csv.DictReader(f) if row['width']=='4')
    pages[36]+=[n(int(small['TRELLIS_COMB'])),small['wins'],f"{100*float(small['reduction']):.2f}%"]
    return pages


def verify(pages,claims):
    for page,words in claims.items():
        for word in words:
            # Count both occurrences of the equal cutoffs in the bar chart.
            needed=words.count(word) if page==23 else 1
            require(pages[page-1].count(word)>=needed,f'page {page} missing {word!r}')


def links():
    urls=subprocess.check_output(['pdfinfo','-url',PDF],timeout=20).decode()
    index=[]
    checked=0
    for line in urls.splitlines()[1:]:
        p,_,url=line.split()
        require(url.startswith('https://'),'non-web address')
        if '/CheickDiakite-yikes/recursive-hardware/blob/' in url:
            rev,target=url.partition('/blob/')[2].split('/',1)
            require(re.fullmatch('[0-9a-f]{40}',rev) and Path(target).is_file(),url)
            if p=='43' and target.endswith('.pdf') and target!='output/pdf/when.pdf':
                index.append(Path(target).stem)
            checked+=1
    require(index==list(REPORTS),'report link order or missing report')
    return checked


if __name__=='__main__':
    pages=printed()
    claims=expected()
    require(sorted(claims)==list(range(1,45)), 'coverage')
    verify(pages,claims)
    for p,words in claims.items():
        for word in words:
            altered = pages[:]
            altered[p-1] = altered[p-1].replace(word, 'incorrect')
            try:
                verify(altered, claims)
            except ValueError:
                continue
            raise ValueError(f'altered text {word!r} on page {p} escaped')
    print(f'{sum(map(len,claims.values()))} text checks on {len(pages)} pages, '
          f'{links()} repository links, a deletion test passed for every checked phrase')
