"""Compare the text extracted from the final PDF to the saved measurements."""
import json
from pathlib import Path
import subprocess
from tools.record import require


def check(raw):
    pages = [page for page in raw.split('\f') if page.strip()]
    require(len(pages)==5,'page count')
    pulse=json.loads(Path('pulse/results.json').read_text())
    second=json.loads(Path('pulse/transfer.json').read_text())
    demo=pulse['demo']
    def row(n,fields):
        line=' '.join(str(x) for x in fields)
        require(sum(' '.join(t.split())==line for t in pages[n-1].splitlines())==1,
                'rendered table drift '+line)
    labels=['Start','First change','Second change','Third change','Fourth change',
            'Best four rows on design data','Exact compiler']
    for i,label in enumerate(labels):
        # Independent orders. The two source files place "exact" in different columns.
        a=pulse['accuracy']['test_hits'][[0,1,2,3,4,6,5][i]]
        b=second['correct'][i]
        row(3,[label,[64,56,48,40,32,32,'35 / 60'][i],f'{a:,}',b])
    for name,x,y in demo['comparisons']:
        row(4,[name,f'{x:,}',f'{y:,}',f'{y-x:,}'])
    for key,label in [('retained','Keep original hardware'),('live','Write a mask'),
                      ('static','Rebuild four times')]:
        bill=pulse['ledger']
        row(5,[label,f"{bill[key+'_s']*1000:,.2f} ms",f"{bill[key+'_cold_s']:.2f} s"])
    for label,counts in [('Optical classifier',demo['dedicated']),
                          ('Semeion classifier',[second['circuits'][k][0]['cells'] for k in ('direct','reduced')]),
                          ('Optical processor',[demo['stages'][0]['comb'],demo['exact']['comb']])]:
        a,b=counts
        row(5,[label,f'{a:,}',f'{b:,}',f'{b-a:+,}'])
    require('39,692' in pages[3] and 'different binaries' in pages[3],'missing reversal')


if __name__=='__main__':
    data=subprocess.check_output(['pdftotext','-layout','output/pdf/pulse.pdf','-'],text=True,timeout=15)
    check(data)
    try:
        check(data.replace('1,271','1,270',1))
    except ValueError:
        print('Five pages and 19 rendered rows agree. Corrupt table rejected.')
    else:
        raise ValueError('mutated table passed')
