"""Type, internal navigation, and vector artwork for the synthesis."""
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from edgepulse.press import Press, R, T, I, H, F, M, width
from tools.record import require

# Reserved binding and footnote margins. Type sizes in points.
L, X, W, N = 42, 570, 528, 28
INK, PAPER, WHITE = '#132B40', '#FFFDF7', '#FFFFFF'
BLUE, TEAL, RED, MUTED = '#204FB1', '#006A58', '#AC391E', '#455F71'
LIGHT, SEA, ROSE = '#E7EEFB', '#E0F2E9', '#FBE8DE'
RULE, DEEP, COOL, GOLD, SKY = '#C7D4D6', '#30506B', '#D9E4F3', '#FFD269', '#98E7DD'
REPO = 'https://github.com/CheickDiakite-yikes/recursive-hardware'
BASE = REPO + '/blob/0397db5fef9834bc3c365659b89f4fc1cb91033f/'
TITLE = 'Can a processor help design its own successor?'


class Book(Press):
    def __init__(self, out):
        self.c = Canvas(str(out),pagesize=(612,792),invariant=1,pdfVersion=(1,7))
        self.c.setCreator('Recursive hardware research project with ReportLab')
        self.c.setAuthor('Recursive hardware research project')
        self.c.setTitle(TITLE)
        self.c.setSubject('A synthesis of fourteen studies and a comparison of eight ways to schedule hardware changes')
        self.n = 0
        self.dark = False
        self.headings = []

    def emblem(self,x,y,col):
        for j in range(3):
            self.curve(x,y,x+18,y+(j-1)*7,col,1.25,True)
            self.dot(x+18,y+(j-1)*7,1.8,col)
        self.dot(x,y,2.3,col)

    def start(self,group,title,dark=False,cover=False):
        if self.n:
            self.c.showPage()
        self.n += 1
        self.dark = dark
        self.headings.append(title)
        self.bg, self.fg, self.accent, self.note, self.stroke = (
            (INK,PAPER,SKY,COOL,DEEP) if dark else (PAPER,INK,BLUE,MUTED,RULE))
        self.c.bookmarkPage(f'page{self.n}')
        self.c.addOutlineEntry(title,f'page{self.n}')
        self.box(0,0,612,792,self.bg)
        self.emblem(L+2,31,self.accent)
        self.label(76,34.5,'Recursive hardware',self.fg,z=9.5)
        self.label(X,34.5,group,self.accent,'right',9.5)
        self.rule(L,50,X,50,self.stroke)
        if not cover:
            size = min(32.5,W/width(title,T,1))
            require(size >= 22.0,('long heading',title))
            self.text(L,95,title,T,size,self.fg,limit=W)
        self.rule(L,749,X,749,self.stroke)
        if cover:
            self.label(L,768,'Interim research report     /     22 December 2026',self.note,z=8.8)
        else:
            self.link(L,768,'Contents',2,9.3,self.note)
            self.link(116,768,'Methods',22,9.3,self.note)
            self.link(187,768,'Sources',26,9.3,self.note)
            self.link(252,768,'All 14 reports',27,9.3,self.note)
        self.text(X,769,f'{self.n:02}    /    {N}',F,9.6,self.fg,'right')

    def body(self,y,msg,end,z=13.4,x=L,w=W,face=R,lead=None,col=None):
        self.para(y,msg,end,x=x,w=w,z=z,f=face,lead=lead or z*1.345,col=col or self.fg)

    def h(self,y,s):
        self.text(L,y,s,T,min(20,W/width(s,T,1)),self.fg,limit=W)

    def sub(self,y,s):
        self.label(L,y,s,self.accent,z=9.65)

    def caption(self,y,s,end=727,x=L,w=W):
        self.para(y,s,end,x=x,w=w,z=11.2,lead=15.25,col=self.note,f=H)

    def refs(self,*links):
        x=L
        for txt,link in links:
            if isinstance(link,str) and not link.startswith('https://'):
                link=BASE+link
            x=self.link(x,733,txt,link,9.85,self.accent)+6
        require(x-24<=X,('links',self.n))

    def line(self,xy,col=BLUE,weight=1):
        path = self.c.beginPath()
        path.moveTo(xy[0][0],792-xy[0][1])
        for x,y in xy[1:]:
            path.lineTo(x,792-y)
        self.c.setStrokeColor(HexColor(col))
        self.c.setLineWidth(weight)
        self.c.drawPath(path)

    def arrow(self,x,y,end,col=MUTED):
        self.rule(x,y,end,y,col,1.1)
        self.line([(end-5,y-4),(end,y),(end-5,y+4)],col,1.1)

    def finish(self):
        require(self.n==N and len(set(self.headings))==N,'incomplete paper')
        self.c.save()
