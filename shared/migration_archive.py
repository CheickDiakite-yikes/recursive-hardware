"""Reconcile the compiler counterfactual and placement sensitivity from command outputs."""
import zipfile,json,sys,hashlib,struct
from pathlib import Path
from tools.record import sha,require,save
from bootstrap.isa import image,read_guest,BASES
from bootstrap.units import evaluate
from .audit import read_arm
from .export import ARCHIVE,files,clean
from .transfer_archive import DATA
from .transfer import BIN,check_output,panel
from .migration import bind,new_panel,packed
from .loop import verify_choice
from .routes import NAMES,SEEDS,summarize,parse

EXTRA=Path('shared/migration.zip')


def export():
    with zipfile.ZipFile(EXTRA,'x') as z:
        for name,p in files(Path('runs/shared'),['migrate','routes']):
            data=p.read_bytes()
            if not (name.endswith('.bin') or p.name=='state'):data=clean(data)
            require(not any(s in data for s in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_')),name)
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    EXTRA.with_suffix('.sha256').write_text(sha(EXTRA)+'  migration.zip\n')


def audit(root=None):
    for f in (ARCHIVE,DATA,EXTRA):require(sha(f)==f.with_suffix('.sha256').read_text().split()[0],'archive')
    with zipfile.ZipFile(ARCHIVE) as base,zipfile.ZipFile(DATA) as transfer,zipfile.ZipFile(EXTRA) as z:
        def get(name):
            data=z.read(name)
            if root and name.endswith(('state','.bin','arm0.out','arm1.out','.v')):
                require((Path(root)/name).read_bytes()==data,'live '+name)
            return data
        def logs(t):
            return [read_arm(get(t+f'arm{i}.out'),get(t+f'ops{i}.bin')) for i in range(2)]
        old=json.loads(transfer.read('transfer2/transfer.json'))
        recs=json.loads(get('migrate/migration.json'))
        for k in ('two_fixed','active'):
            recs[k]=json.loads(get('routes/'+k+'/complete.json'))
        choice=recs['inherited']['choice']
        loc='migrate/inherited/try0/select/'
        a,b=logs(loc+'search/')
        c,d=logs(loc+'direct/')
        words={tuple(t):w for t,w in choice['words']}
        require(len(words)==6 and a==c and a['events']==b['events'] and
                d['events']==[a['events'][0]]+a['events'][-7:] and not d['custom'],'planner arms')
        selected=verify_choice(b,words)
        require([list(t) for t in sorted(selected,key=lambda w:-words[w])]==choice['winner'],'portfolio')
        require(a['custom']==0 and b['stamps'][-8][-1]>0,'design use')
        require(len(a['events'])-8==20,'plan count')
        summary={'planner':[a['cycles'],b['cycles'],d['cycles']],'reuse':{},'raw':{}}
        for name,rec in recs.items():
            h=('routes/' if name in ('two_fixed','active') else 'migrate/')+name+'/try0/'
            require(b'SUCCESS!' in get(h+'proof.out') and b'FAIL!' in get(h+'fault.out')
                    and json.loads(get(h+'witness.json'))['signal'],'proof')
            if name!='inherited':
                for r in rec['routes']:
                    require(r==parse(json.loads(get(h+f"route{r['seed']}.json")),r['seed']),'initial routing')
            else:
                require(get(h+'extension.v')==base.read('closed/child/try0/extension.v'),'inherited RTL')
            for label,v in rec['matrix'].items():
                code=read_guest(base.read(BIN[label]+'/guest.bin'))
                path,links=bind(code,rec['units'])
                require(v['links']==links,'map')
                for task,ws in list(panel())+(list(new_panel()) if label=='support' else []):
                    row=v['rows'][task]
                    if v['reused'] and task in old[label]['rows']:
                        before,after,u1,u2,value,state=old[label]['rows'][task]
                        require([before,after,[u1,u2],value,state]==row,'reused')
                        continue
                    t=h+label+'/'+task+'/'
                    require(get(t+'image.bin')==image([code,path],*packed(ws)),'image')
                    off,on=logs(t)
                    require(off['events']==on['events'] and off['custom']==0,'events')
                    hits=[0]*len(rec['units'])
                    for start,stop,pc,w,x,y,res in struct.iter_unpack('<7I',get(t+'ops1.bin')):
                        u=w>>25
                        require(start<stop and BASES[1]<=pc<BASES[1]+4*len(path) and
                                w==path[(pc-BASES[1])//4] and evaluate(rec['units'][u]['expr'],x,y,[])==res,'retire')
                        hits[u]+=1
                    require(row==[off['cycles'],on['cycles'],hits,check_output(label,on['events'],ws),
                                 hashlib.sha256(get(t+'state')).hexdigest()],'measurement')
                if name=='inherited':
                    summary['reuse'][label]=[old[label]['before'],old[label]['after'],
                        sum(row[1] for key,row in v['rows'].items() if key.startswith('q'))]
        fresh={}
        for k in NAMES:
            fresh[k]=[parse(json.loads(get(f'routes/holdout/{k}{s}/try0/report.json')),s) for s in SEEDS]
        summary['designs']=summarize(recs,fresh)
        require(json.loads(get('routes/routes.json'))==summary['designs'],'summary')
        if root:require(json.loads((Path(root)/'routes/routes.json').read_text())==summary['designs'],'live routes')
        summary['raw']={k:{t:r[:4] for t,r in v['matrix']['support']['rows'].items() if t.startswith('new')}
                        for k,v in recs.items()}
        return summary


if __name__=='__main__':
    if '--export' in sys.argv:export()
    info=audit(sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].startswith('--') else None)
    if '--export' in sys.argv:save(Path('shared/migration.json'),info)
    require(info==json.load(open('shared/migration.json')),'table')
    print('Verified planner',info['planner'])
    for k,v in info['designs'].items():print(k,v['cycles'],v['logic'],v.get('median'),v.get('wins'))
