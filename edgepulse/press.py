"""Vector drawing helpers for the print edition. Coordinates in points from top left."""
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from tools.record import require


R, T, I = 'SourceSerif', 'SourceSemibold', 'SourceItalic'
H, F, M = 'Helvetica', 'Helvetica-Bold', 'Courier-Bold'
for family, face in [(R,'Regular'),(T,'Semibold'),(I,'It')]:
    path = Path(__file__).parent/'fonts'/f'SourceSerif4-{face}.ttf'
    pdfmetrics.registerFont(TTFont(family, str(path)))

ink, dim, jade, rust = '#112F38', '#435C63', '#00695C', '#AC3B1C'
paper, white, line, pale, peach = '#FEFCF6','#FFFFFF','#C8D6D4','#E0F1E9','#FAE7D9'
mint, gold, darkline, soft = '#7FE0BF','#FFC37D','#335963','#CCE0DF'
blue, gray = '#305A91', '#E9EEEF'
W, L, X, Y = 528, 42, 570, 792
N = 15


def width(s, f, z):
    return pdfmetrics.stringWidth(str(s),f,z)


class Press:
    def __init__(self, path):
        self.c = Canvas(str(path), pagesize=(612,Y), invariant=1, pdfVersion=(1,7))
        self.c.setTitle('Building only the final circuit saved time | Pulse II')
        self.c.setAuthor('Pulse II research project')
        self.c.setSubject('What repeated hardware specialization bought on two handwriting tasks')
        self.n = 0
        self.dark = False

    def box(self,x,y,w,h,col,rad=0):
        self.c.setFillColor(HexColor(col))
        if rad:
            self.c.roundRect(x,Y-y-h,w,h,rad,fill=1,stroke=0)
        else:
            self.c.rect(x,Y-y-h,w,h,fill=1,stroke=0)

    def dot(self,x,y,r,col):
        self.c.setFillColor(HexColor(col))
        self.c.circle(x,Y-y,r,fill=1,stroke=0)

    def rule(self,x,y,u,v,col=line,weight=.7,dashes=None):
        self.c.setStrokeColor(HexColor(col))
        self.c.setLineWidth(weight)
        if dashes:
            self.c.setDash(dashes)
        self.c.line(x,Y-y,u,Y-v)
        if dashes:
            self.c.setDash()

    def curve(self,x,y,u,v,col,weight=1.2,horizontal=False):
        self.c.setStrokeColor(HexColor(col))
        self.c.setLineWidth(weight)
        a,b=(x+u)/2,Y-(y+v)/2
        if horizontal:
            self.c.bezier(x,Y-y,a,Y-y,a,Y-v,u,Y-v)
        else:
            self.c.bezier(x,Y-y,x,b,u,b,u,Y-v)

    def text(self,x,y,s,f=R,z=13,col=ink,align='left',limit=None):
        s=str(s)
        w=width(s,f,z)
        x-={'left':0,'center':w/2,'right':w}[align]
        require(12<=x and x+w<=600 and 11<=y<783 and (limit is None or w<=limit+.01),
                (self.n,s,x,w,y,limit))
        self.c.setFont(f,z)
        self.c.setFillColor(HexColor(col))
        self.c.drawString(x,Y-y,s)
        return x+w

    def para(self,y,s,stop,x=L,w=W,z=13.3,f=R,col=ink,lead=None):
        for row in simpleSplit(s,f,z,w):
            require(y<=stop,(self.n,y,stop,row))
            self.text(x,y,row,f,z,col,limit=w)
            y+=lead or z*1.34
        return y

    def mark(self,x,y,col):
        for j,h in enumerate([4,9,14,7,11,4]):
            self.box(x+3.4*j,y-h/2,2.1,h,col)

    def label(self,x,y,s,col=jade,align='left',z=9.3):
        return self.text(x,y,s.upper(),F,z,col,align)

    def link(self,x,y,s,href,z=10,col=jade):
        end=self.text(x,y,s,F,z,col)
        self.rule(x,y+2.5,end,y+2.5,col,.5)
        area=(x,Y-y-4,end,Y-y+z+2)
        if isinstance(href,int):
            self.c.linkRect('',f'page{href}',area,relative=0,thickness=0)
        else:
            self.c.linkURL(href,area,relative=0,thickness=0)
        return end+18

    def page(self,section,title,*,dark=False,cover=False):
        if self.n:
            self.c.showPage()
        self.n+=1
        self.dark=dark
        c=self.c
        c.bookmarkPage('page'+str(self.n))
        c.addOutlineEntry(title,'page'+str(self.n))
        bg,fg,sub,div=(ink,paper,mint,darkline) if dark else (paper,ink,jade,line)
        self.box(0,0,612,Y,bg)
        if cover:
            self.box(0,0,612,370,ink)
            fg,sub,div=paper,mint,darkline
        self.mark(L,31,sub)
        self.text(L+28,35,'PULSE   /   II',F,11,fg)
        self.label(X,35,section,sub,'right')
        self.rule(L,49,X,49,div)
        if not cover:
            z=min(31.5, W/width(title,T,1))
            self.text(L,94,title,T,z,fg)
        self.rule(L,749,X,749,darkline if dark else line)
        self.text(L,767,'EXPLORATORY STUDY     /     22 DEC 2026',F,8.6,soft if dark else dim)
        if self.n>1:
            self.link(354,767,'Findings',1,8.7,sub)
            self.link(414,767,'Evidence',9,8.7,sub)
        self.text(X,767,f'{self.n:02}    /    {N}',F,9,soft if dark else dim,'right')

    def grid(self,x,y,size,bits,on=ink,off=gray,gap=.10,rounding=.07):
        """A bit per cell, left to right, then top to bottom, as in pulse.data_model."""
        cell=size/8
        pad=cell*gap/2
        for i in range(64):
            self.box(x+(i%8)*cell+pad,y+(i//8)*cell+pad,cell-2*pad,
                     cell-2*pad,on if bits>>i&1 else off,rounding*cell)

    def table(self,y,xs,heads,rows,*,h=24,hot=None,z=10.7,head=9.4):
        """Left edge of first column, then right edges of numerical columns."""
        def draw(v,yy,kind,sz,color):
            left=L
            for i,(x,s) in enumerate(zip(xs,v,strict=True)):
                font=kind if i else F
                w=width(s,font,sz)
                require(not i or x-w>=left+6,(self.n,s,yy,left,x-w))
                self.text(x,yy,s,font,sz,color,'right' if i else 'left')
                left=x if i else x+w
        draw(heads,y,F,head,dim)
        self.rule(L,y+8,X,y+8,ink,1)
        for i,row in enumerate(rows):
            yy=y+h*(i+1)
            if i==hot:
                self.box(L-5,yy+8-h,W+10,h,pale)
            draw(row,yy,F if i==hot else H,z,jade if i==hot else ink)
            self.rule(L,yy+8,X,yy+8)
        return yy+8

    def save(self):
        require(self.n==N,'incomplete publication')
        self.c.save()
