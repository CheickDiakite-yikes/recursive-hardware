"""Check the numerical statements and link them to an independently rebuilt ledger."""
import csv,json,lzma,subprocess,sys
from pathlib import Path
from math import isclose
from tools.record import require
from .study import BASE,read
from .demo import payload
from .costs import table,compute
from .archive import Archive
from .model import digest
from .unused import FILE


def check():
    d=payload()
    e=Archive()
    data,frequencies=compute()
    avg=data['mean_complete'];r=read(BASE/'analysis.json')
    require(data==read(BASE/'costs.json'),'cost summary')
    t=table('transitions');chips=table('circuits')
    require((len(chips),len(t),len(frequencies),r['images'],r['completed'])==(19,17,18,57,5),'scope')
    require([min(int(x['cells']) for x in chips[1:]),max(int(x['cells']) for x in chips[1:]),int(chips[0]['cells'])]==[1688,1790,2227],'cells')
    require([int(x['jobs']) for x in table('histories')]==[4,4,3,4,4,4],'jobs')
    require(d['trial'][-1]==12 and len(d['trial'])==22 and max(d['trial'][:-1])<12 and d['build']==8.488,'case')
    require(d['total']==2432990670 and len(d['graphs'])==6 and len({x[1] for x in d['classes']})==4,'census')
    require(sum(x['factorizations'] for x in read(BASE/'capacity.json')['exhaustive'])==33032,'small cases')
    bit=read(BASE/'roundtrip.json')
    require(len(bit)==57 and all(digest(e.read(k))==h for k,h in bit.items()),'packed files')
    require((data['tries'],data['calls'],data['setup_saved'])==(222,1144,7764),'savings')
    require(all(float(z['residual'])==0 for z in t),'prediction')
    require(round(avg['penalty_s'],2)==26.52 and round(avg['guest_saved']/25)==334,'economics')
    require(data['first_only_lower_bound_s']>3.62 and isclose(avg['guest_saved'],8346.2),'lower bound')
    require(round(read(BASE/'native.json')['median_us_job'],2)==0.56,'native')
    for sample,counts in [('screen',[256,251,8,0,17,14,1]),('dual',[256,252,18,0,18,11,2])]:
        s=read(BASE/(sample+'.json'))
        require([s[k] for k in ['started','eligible','declared','false']]+[s['non_ready'][k] for k in ['graph','probes','sample']]==counts,'stops')
    require([s['simple'],s['first'],s['counted'],s['eligible']-s['counted'],round(s['mean_overhead'])]==[11,13,61,191,8634],'charge')
    p=read(BASE/'probe.json')
    require([p[k] for k in ['n','eligible','original','after','rescued','possible','impossible','flags']]==[512,502,432,465,33,33,36,36],'rescue')
    require(round(100*p['conditional'][1],1)==89.6,'interval')
    require([table('probe')[241][k] for k in ['i','potential','exact']]==['241','19','41'],'unrecoverable')
    require(len(read(BASE/'attack.json')['twins'])==32,'old witnesses')
    pairs=json.loads(lzma.decompress(FILE.read_bytes()))
    require(len(pairs)==9 and sum(len(v['transactions']) for z in pairs for v in z['traces'])==630,'pairs')
    require(all(v['changed_values']>0 for z in pairs for v in z['traces']),'values must differ')
    for row in table('claims'):
        require(all(row.values()) and all((BASE/f).exists() for f in row['evidence'].split('|')),'claim evidence')
    if '--pdf' in sys.argv:
        out=subprocess.check_output(['pdftotext','-layout','output/pdf/six.pdf','-'],text=True,timeout=15)
        require(out.count('\f')==10,'pages')
        plain=' '.join(out.split())
        for phrase in ['Six choices left','3,488','3,576','28,266','334 millionths','26.52','1,144','11.007','37.524','0.646','20,431','4,235','33,032','89.6%','95%','8,634','41 possible','3.63','3.17','2,227','1,790','465 tasks instead of 432','225,792,840','32.98 expected']:
            require(phrase in plain,'PDF missing '+phrase)
    print('Report evidence and scope verified')


if __name__=='__main__':check()
