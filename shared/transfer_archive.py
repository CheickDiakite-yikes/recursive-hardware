"""Transfer archive, replay and live-to-archive comparison. The aborted run is separate."""
import sys,json,hashlib,zipfile,struct
from pathlib import Path
from tools.record import sha,require,save
from bootstrap.isa import BASES,read_guest,image
from bootstrap.units import evaluate
from .export import ARCHIVE,files,clean
from .audit import read_arm
from .transfer import BIN,panel,map_code,aggregate,check_output,packed

DATA=Path('shared/transfer.zip')


def export():
    with zipfile.ZipFile(DATA,'x') as z:
        for name,p in files(Path('runs/shared'),['transfer','transfer2']):
            data=p.read_bytes()
            if not (name.endswith('.bin') or p.name=='state'):data=clean(data)
            require(not any(s in data for s in (b'/Users/',b'/private/',b'/var/folders/',b'ghp_')),name)
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    DATA.with_suffix('.sha256').write_text(sha(DATA)+'  transfer.zip\n')


def audit(root=None):
    for f in (ARCHIVE,DATA):require(sha(f)==f.with_suffix('.sha256').read_text().split()[0],'archive')
    with zipfile.ZipFile(ARCHIVE) as base,zipfile.ZipFile(DATA) as z:
        def get(name):
            data=z.read('transfer2/'+name)
            if root:require(data==(Path(root)/name).read_bytes(),'live '+name)
            return data
        unitlist=json.loads(base.read('closed/child/complete.json'))['units']
        for file in ['extension.v','fault.v','spec.v']:
            require(base.read('closed/child/try0/'+file)==get('core/try0/'+file),'RTL')
        table=json.loads(get('transfer.json'))
        require(set(table)==set(BIN),'firmware inventory')
        for label,p in BIN.items():
            code=read_guest(base.read(p+'/guest.bin'))
            path,links,overlap=map_code(code,unitlist)
            v=table[label]
            require(v['links']==list(map(list,links)) and overlap==v['skipped'],'eligibility')
            for task,ws in panel():
                t=label+'/try0/'+task+'/'
                im=get(t+'image.bin')
                require(im==image([code,path],*packed(ws)),'image')
                digest=hashlib.sha256(get(t+'state')).hexdigest()
                logs=[get(t+f'ops{i}.bin') for i in range(2)]
                a,b=[read_arm(get(t+f'arm{i}.out'),logs[i]) for i in range(2)]
                require(not a['custom'] and a['events']==b['events'],'events')
                hits=[0,0]
                for s,e,pc,w,x,y,out in struct.iter_unpack('<7I',logs[1]):
                    u=w>>25
                    require(s<e and BASES[1]<=pc<BASES[1]+4*len(path) and
                            w==path[(pc-BASES[1])//4] and evaluate(unitlist[u]['expr'],x,y,unitlist)==out,'PCPI')
                    hits[u]+=1
                score=check_output(label,a['events'],ws)
                require(v['rows'][task]==[a['cycles'],b['cycles'],*hits,score,digest],'transfer')
            require(all(v[k]==x for k,x in aggregate(v['rows']).items()),'summary')
        return table


if __name__=='__main__':
    if '--export' in sys.argv:export()
    data=audit(sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].startswith('--') else None)
    if '--export' in sys.argv:save(Path('shared/transfer.json'),data)
    require(data==json.load(open('shared/transfer.json')),'transfer table')
    for k,v in data.items():print(k,v['hits'],v['wins'],v['losses'],'%.3f%%'%(v['improvement']*100))
