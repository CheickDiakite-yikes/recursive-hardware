"""Reconstruct the interactive note from circuit, fork, formal witness and ambiguity logs."""
from collections import Counter
from math import comb
import sys,json,lzma
from tools.record import require
from .archive import Archive
from .study import read,BASE
from .capacity import product_mask
from .model import digest
from .unused import cases,matches
from unseen.inspect import parse
from .costs import table


def payload():
    e=Archive()
    a=e.json('stop2.json')['rows']
    c=read(BASE/'capacity.json')['blocks']['2']
    live=c['full']['live']
    graphs=[];seen=[];classes=[];counts=Counter();partial=Counter()
    for k in range(1<<len(live)):
        m=sum(1<<j for x,j in enumerate(live) if k>>x&1)
        g=product_mask(a,m);v=tuple(g[j] for j in c['probes'])
        if g not in graphs:graphs.append(g)
        if v not in seen:seen.append(v)
        full=graphs.index(g);visible=seen.index(v)
        w=sum(comb(32-len(live),z) for z in range(33-len(live)) if 16<=z+k.bit_count()<=23)
        counts[full]+=w;partial[visible]+=w
        classes.append([full,visible,w])
    require(sorted(counts.values())==c['full']['classes'] and sorted(partial.values())==c['seen']['classes'],'mass')
    key='l2g2w/try0/'
    line=e.json('l2g2w/complete.json')
    require(line['next']==a,'lineage')
    markers=[];taking=False
    for s in e.read(key+'sim.out').decode().splitlines():
        if s.startswith('M '):taking=s=='M 0'
        if taking and s.startswith('E 5 '):markers.append(int(s.split()[2]))
    require(markers[-1]==12 and len(markers)==line['tried'],'trial')
    pivot=next(x for x in table('transitions') if x['lineage']=='2' and x['gen']=='2')
    chip=next(x for x in table('circuits') if x['key']=='chip2_3')
    proof='chip2_3/try0/'
    witness={s['name']:s.get('data',[s['wave'][0]])[0] for s in e.json(proof+'witness.json')['signal']}
    require(int(witness['a'],2)==0 and int(witness['op'],2)==0x400002b and
            b'model found: FAIL!' in e.read(proof+'mutant.out') and b'no model found: SUCCESS!' in e.read(proof+'proof.out'),'witness')
    pair=json.loads(lzma.decompress((BASE/'unused.xz').read_bytes()))[0]
    i,(u,v,addr)=next(cases())
    require(i==pair['index'] and addr==pair['offset']&~3,'example')
    tau=parse(pair['traces'][0]['log'])[1][3,7]
    timing=next(t for tag,word,t,*_ in tau['events'] if tag==3 and word==0xb0000060)+1
    return dict(graphs=graphs,live=live,classes=classes,counts=list(counts.values()),total=c['full']['total'],
                probes=c['probes'],checkpoint=digest(e.read(key+'saved')),fork=pivot,trial=markers,
                single=line["stats"]["2"]["emission"],build=round(float(chip['all_s']),3),bit=chip['bit7'],area=chip['cells'],
                example=dict(index=i,offset=hex(pair['offset']),bit=pair['xor'].bit_length()-1,timing=timing,
                             choices=[matches(u),matches(v)]))


if __name__=='__main__':
    body=(BASE/'page.in').read_text().replace('__EVIDENCE__',json.dumps(payload(),separators=(',',':')))
    if '--write' in sys.argv:(BASE/'six.html').write_text(body)
    else:require(body==(BASE/'six.html').read_text(),'stale demonstration')
