"""Fail closed if central statements, manuscript inputs or provenance drift."""
from pathlib import Path
import csv,json
from .units import require,sha
from .audit import frozen,ROOT,Bundle

def read(file):return json.loads((Path('drift/tables')/file).read_text())
def table(file):
    with open('drift/tables/'+file) as f:return list(csv.DictReader(f))
def verify():
    cfg=frozen()['cfg']
    a,b,r=map(read,['results.json','early.json','risk.json'])
    fw=a['primary']
    require(fw['ties']==32 and fw['plan']==['u']*8 and fw['totals']['static']==fw['totals']['lower']==2620832,'bank')
    require(cfg['hardware']['u']['cells']==2248 and cfg['capacity']==2260,'capacity')
    require(a['ledger']['simulations']==15960 and a['ledger']['custom']==3554880,'transactions')
    require([q['low'] for q in table('capacity.csv') if int(q.get('switches') or 0)]==['2244'],'sweep')
    pairs=table('resident.csv')
    x=min(pairs,key=lambda v:float(v['fraction']))
    require(x['seed']=='52014' and x['adaptive']=='165460' and x['static']=='172180','least favorable')
    require(a['single_wins']==32 and a['net_cycles']['0']==609280 and a['delay_us']==190.4,'switches')
    require(a['distinct']['n']==96 and a['distinct']['finalists']==15 and a['distinct']['saved']==83520,'change')
    require(a['repeated']['n']==256 and a['repeated']['saved']==983040,'repeat')
    require(a['synthetic']['miss']==a['synthetic']['switched']==0 and b['synthetic']['fixed']==1733935 and
            b['synthetic']['online']==1744175,'early outcomes')
    require(a['uci']['worse']==36 and a['uci']['switched']==9 and a['uci']['raw']==a['uci']['bypass_loss'],'digits')
    require(r['images']==69 and r['better_than_prior']==43 and min(t['expected'] for t in r['radii'])>.20,'geometry')
    require(r['main']['uci']['any_improves']==0 and r['main']['synthetic']['selected_improves']==384,'risk')
    require(sum(int(x['matched']) for x in table('controls.csv'))==216,'controls')
    h=Bundle(ROOT/'hardware.zip')
    require(h.get('rewrite/101/proof.json')['bdd']['rows']==2**32,'counter')
    require(h.get('screen/d01234567/report.json')['routes'][0]['TRELLIS_COMB']==3256,'screen')
    h.close()
    v=Path('drift/paper/values.tex').read_text()
    checks={'lowgain':a['resident']['statistics']['fraction']['mean'],
        'offgain':a['resident']['statistics']['vs_offline']['mean'],
        'speed':1-b['synthetic']['fixed']/a['resident']['totals']['adaptive'],
        'crossrate':r['expected']['cross'],'posrate':r['expected']['prior']}
    for name,x in checks.items():
        require(('\\v'+name+'}{'+f'{x*100:.2f}'+'\\%}') in v,'paper drift '+name)
    print('Verified primary tie, capacity, secondary estimates, adverse stream, control and image claims.')
if __name__=='__main__':verify()
