"""Check the delivered PDF with Poppler, without importing any rendering code."""
from fractions import Fraction
import json
from math import ceil
from pathlib import Path
import re
import subprocess
from tools.record import require
from .evidence import read, REPORTS

PDF = 'output/pdf/successor.pdf'


def printed():
    raw = subprocess.check_output(['pdftotext', '-layout', PDF, '-'],timeout=20).decode()
    pages = [' '.join(p.split()) for p in raw.split('\f') if p.strip()]
    require(len(pages)==28, 'page count')
    for i,p in enumerate(pages,1):
        require(p.endswith(f'{i:02} / 28') and '�' not in p and len(p)>290,
                f'page numbering or text on {i}')
    return pages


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
        24:[n(r['chains']['g3_saved']),n(r['chains']['bank_wins']),n(d['programmable_cells']),
            f"{deploy['setup_s']:.2f}",n(ceil(deploy['setup_s']/deploy['saving_per_round_s'])),
            '41 outputs','117 later'],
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
