"""Vector figures and checked manuscript inputs from the audited tables."""
import json,csv,statistics
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from .units import require
from .audit import ROOT,Bundle
from .report import table

D=Path('drift/tables')
O=Path('drift/paper')
def rows(n):
    with (D/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def read(n):return json.loads((D/(n+'.json')).read_text())
ink='#152C39';green='#007364';brown='#B04325';slate='#4E636F';pale='#E8F4F0';line='#D3DDDF'
def draw(name,h):
    return canvas.Canvas(str(O/(name+'.pdf')),pagesize=(490,h),invariant=1)
def label(c,x,y,v,fontsize=9,color=ink,align='left',bold=False):
    c.setFillColor(HexColor(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',fontsize)
    {'right':c.drawRightString,'left':c.drawString,'center':c.drawCentredString}[align](x,y,str(v))
def rect(c,x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,y,w,h,fill=1,stroke=0)
def rule(c,x,y,x2,y2,color=line,w=.7):
    c.setStrokeColor(HexColor(color));c.setLineWidth(w);c.line(x,y,x2,y2)
def arrow(c,x,y):
    rule(c,x,y,x+18,y,slate)
    for h in [-3,3]:rule(c,x+14,y+h,x+18,y,slate)
def bars(a,b):
    c=draw('comparison',165)
    label(c,0,150,'SYNTHETIC SEARCH COST',9,slate,bold=True)
    label(c,489,150,'Guest cycles across 384 jobs',9,slate,'right')
    maximum=b['synthetic']['fallback']*3.2
    for j,(title,x,color) in enumerate([
        ('Full search, fixed',a['resident']['totals']['static'],ink),
        ('Full search, last winner',a['resident']['totals']['adaptive'],green),
        ('Screen only, fixed',b['synthetic']['fixed'],brown),
        ('Screen only, last winner',b['synthetic']['online'],brown)]):
        y=120-j*28
        label(c,0,y+2,title,10)
        rect(c,135,y-3,276*x/maximum,17,color)
        label(c,488,y+2,f'{x:,}',10,ink,'right',True)
    rule(c,0,20,490,20)
    label(c,0,6,'All four schedules selected the same winners on this synthetic sample.',9,slate)
    c.save()
def effect(a):
    c=draw('pairs',156)
    xs=sorted(rows('resident'),key=lambda r:float(r['fraction']))
    label(c,0,142,'FRACTION OF FIXED CYCLES SAVED',9,slate,bold=True)
    label(c,490,142,'32 streams, ordered by effect',9,slate,'right')
    for z in range(0,21,5):
        y=24+z*5.25
        rule(c,30,y,490,y)
        label(c,26,y-3,str(z)+'%',8,slate,'right')
    for j,r in enumerate(xs):
        x=33+j*14.27
        rect(c,x,24,10,525*float(r['fraction']),green)
        rect(c,x,24+525*float(r['vs_offline'])-1.3,10,2.6,'#E89555')
    label(c,30,6,'Green bars use the development winner. Orange ticks use the best fixed choice for each stream.',8.6,slate)
    c.save()
def hardware_chart():
    w=rows('work');c=draw('cost',192)
    label(c,0,178,'AREA AND FIXED SEARCH COST',9,slate,bold=True)
    label(c,489,178,'Common clock, 25 MHz',9,slate,'right')
    X=lambda x:35+(x-2050)*1.35
    Y=lambda x:25+(x/1e6-2)*29
    for t in [2,3,4,5,6]:
        rule(c,35,Y(t*1e6),482,Y(t*1e6))
        label(c,30,Y(t*1e6)-3,f'{t}M',8,slate,'right')
    for x in range(2050,2351,50):label(c,X(x),12,x,8,slate,'center')
    for t in [2120,2260]:
        rule(c,X(t),25,X(t),159,brown,.8)
        label(c,X(t),162,f'{t} cap',8,brown,'center',True)
    for r in w:
        c.setFillColor(HexColor(green if r['kind']=='u' else ink))
        c.circle(X(int(r['cells'])),Y(int(r['total'])),3.7 if r['kind']=='u' else 2.4,fill=1,stroke=0)
    label(c,147,133,'Single resident',9,ink,bold=True)
    label(c,65,154,'Hamming',8,slate,'center')
    label(c,287,68,'Zero wait, 2248 cells',9,green,'right',True)
    rule(c,289,65,X(2248)-3,Y(2620832)+3,green)
    label(c,483,62,'Time-shared banks',9,ink,'right',True)
    label(c,490,0,'Whole-core logic cells',8,slate,'right')
    c.save()
def losses(risk):
    c=draw('riskplot',149)
    label(c,0,136,'EXPECTED BIT ERROR BY FIXED RADIUS',9,slate,bold=True)
    label(c,490,136,'1728 UCI test images',9,slate,'right')
    for j,x in enumerate(risk['main']['uci']['fixed']):
        h=x['expected']*240
        rect(c,12+j*52,21,29,h,brown)
        label(c,26+j*52,26+h,f'{100*x["expected"]:.1f}%',8,ink,'center')
        label(c,26+j*52,7,x['radius'],9,slate,'center')
    rule(c,0,21+240*.18,410,21+240*.18,green,1.4)
    label(c,490,62,'Raw 18%',9,green,'right',True)
    c.save()
def generate():
    a=read('results');b=read('early');r=read('risk')
    bars(a,b);effect(a);hardware_chart();losses(r)
    h=Bundle(ROOT/'hardware.zip')
    costs=[]
    for k,spec in h.get('choices.json').items():
        if spec['mapping'].startswith('rewrite/'):
            prefix=spec['mapping']+'/'
        else:
            prefix=spec['mapping']+'/'+k+'/'
            prefix+=h.get(prefix+'done.json')['attempt']+'/'
        events=h.events(prefix+'events.jsonl')
        phases={e['stage']:e['wall_s'] for e in events}
        costs.append(dict(kind=k,logic=spec['cells'],synthesis=phases['synth'],routing=sum(phases[f'pnr{j}'] for j in [7,19,41])))
    table(D/'setup.csv',costs)
    h.close()
    f=a['resident'];u=a['uci'];s=a['synthetic'];t=f['totals']
    pct=lambda x:f'{100*x:.2f}\\%'
    num=lambda x:f'{x:,}'
    macro=dict(njobs=num(a['ledger']['simulations']),nops=num(a['ledger']['custom']),primary=pct(a['primary']['statistics']['fraction']['mean']),
        lowgain=pct(f['statistics']['fraction']['mean']),lo=pct(f['statistics']['fraction']['ci'][0]),
        hi=pct(f['statistics']['fraction']['ci'][1]),offgain=pct(f['statistics']['vs_offline']['mean']),
        ordergain=pct(f['statistics']['order_gain']['mean']),rep=pct(a['repeated']['saved']/(a['repeated']['saved']+a['distinct']['saved'])),
        threshold=f"{a['delay_us']:.1f}",speed=pct(1-b['synthetic']['fixed']/t['adaptive']),
        srate=pct(s['race_loss']/s['bits']),urate=pct(u['race_loss']/u['bits']),rawrate=pct(u['raw']/u['bits']),
        cleanrate=pct(s['raw']/s['bits']),shortuc=pct(u['short_loss']/u['bits']),predicted=pct(r['main']['uci']['selected']),
        posrate=pct(r['expected']['prior']),crossrate=pct(r['expected']['cross']),sharedrate=pct(r['expected']['lookup']),
        hostsec=f"{a['ledger']['batch_wall']:.1f}",hostbytes=num(a['ledger']['run_bytes']),
        setuptime=f"{sum(c['synthesis']+c['routing'] for c in costs if c['kind'].startswith('d') and c['kind']!='d'):.2f}")
    (O/'values.tex').write_text(''.join('\\newcommand{\\v'+k+'}{'+v+'}\n' for k,v in macro.items()))
if __name__=='__main__':generate()
