"""Test the strongest fixed designs with alternative ECP5 logic mapping."""
from .units import Run,Path,sys,unit,system,save,sha,fits,json,LIMITS
from .compact import compact
from .challenge import challenger

def screen(base):
    for flags,label in [('-nowidelut','lut4'),('-noflatten','hier')]:
        for name,txt in [('ut',challenger('ut')),('s4',unit('s4')),('cs4',compact('s4')),('all',unit('d01234567'))]:
            folder=Path(base)/(label+'-'+name)
            if (folder/'report.json').exists():continue
            r=Run(folder)
            (r.d/'extension.v').write_text(txt)
            (r.d/'system.v').write_text(system())
            net=r.d/'net.json'
            r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 {flags} -top system -json {net}',timeout=90)
            rows=[]
            for seed in [7,19,41]:
                rpt=r.d/f'route{seed}.json'
                r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
                       '--seed',seed,'--threads','1','--json',net,'--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=90)
                obj=json.loads(rpt.read_text())
                f,=obj['fmax'].values()
                rows.append(dict(seed=seed,mhz=f['achieved'],**{m:obj['utilization'][m]['used'] for m in LIMITS}))
                if not fits(rows):break
            save(r.d/'report.json',dict(kind=folder.name,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v')))
            print(folder.name,rows[0]['TRELLIS_COMB'],fits(rows),flush=True)

if __name__=='__main__':screen(sys.argv[1])
