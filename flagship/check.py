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

PDF = 'output/pdf/successor.pdf'


def printed():
    raw = subprocess.check_output(['pdftotext', '-layout', PDF, '-'],timeout=20).decode()
    pages = [' '.join(p.split()) for p in raw.split('\f') if p.strip()]
    require(len(pages)==28, 'page count')
    for i,p in enumerate(pages,1):
        require(p.endswith(f'{i:02} / 28') and '�' not in p and len(p)>290,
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
    return vals


def verify(pages,claims):
    for page,words in claims.items():
        for word in words:
            require(word in pages[page-1],f'page {page} missing {word!r}')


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
            if p=='27' and target.endswith('.pdf'):
                index.append(Path(target).stem)
            checked+=1
    require(index==list(REPORTS),'report link order or missing report')
    return checked


if __name__=='__main__':
    pages=printed()
    claims=expected()
    require(sorted(claims)==list(range(1,29)), 'coverage')
    verify(pages,claims)
    for p,words in claims.items():
        altered=pages[:]
        altered[p-1]=altered[p-1].replace(words[0],'incorrect')
        try:
            verify(altered,claims)
        except ValueError:
            continue
        raise ValueError(f'altered page {p} escaped')
    print(f'{sum(map(len,claims.values()))} text checks on {len(pages)} pages, '
          f'{links()} repository links, one deliberate text change rejected per page')
