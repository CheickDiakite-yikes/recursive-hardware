"""Optional release audit. Run in the Git checkout with pypdf and pdfplumber."""
import re
import subprocess

import pdfplumber
from pypdf import PdfReader
from tools.record import require
from .check import PDF


def audit():
    pdf=PdfReader(PDF)
    require([pdf.get_destination_page_number(d) for d in pdf.outline]==list(range(44)),
            'missing or out-of-order bookmark')
    refs={p.indirect_reference.idnum:i for i,p in enumerate(pdf.pages,1)}
    links,web=0,0
    local=set()
    for page,content in enumerate(pdf.pages,1):
        jumps=[]
        for obj in content['/Annots']:
            entry=obj.get_object()
            require(entry['/Subtype']=='/Link','annotation')
            x,y,right,top=entry['/Rect']
            require(0<x<right<612 and 0<y<top<792, 'link outside page')
            if '/Dest' in entry:
                dest=refs[entry['/Dest'][0].idnum]
                jumps.append((float(x),dest))
                links+=1
            else:
                uri=entry['/A']['/URI']
                require(uri.startswith('https://'),'bad URI')
                web+=1
                match=re.fullmatch(r'https://github.com/CheickDiakite-yikes/recursive-hardware/blob/([0-9a-f]{40})/(.+)',uri)
                if match:
                    rev,path=match.groups()
                    local.add((rev,path))
        if page==1:
            require([j for x,j in jumps]==[2,3,43],jumps)
        else:
            require([j for x,j in jumps[:4]]==[2,38,42,43],(page,jumps))
        if page==2:
            require([j for x,j in jumps[4:]]==[3,9,12,29,36],jumps)
    for rev in {r for r,f in local}:
        files=set(subprocess.check_output(['git','ls-tree','-r','--name-only',rev],timeout=20)
                  .decode().splitlines())
        require(all(f in files for r,f in local if r==rev),f'missing target at {rev}')
    with pdfplumber.open(PDF) as book:
        for i,p in enumerate(book.pages,1):
            require(all(41.8 < ch['x0'] <= ch['x1'] < 570.2 and ch['top']>16 and ch['bottom']<780
                        for ch in p.chars),f'text beyond margins on page {i}')
    print('44 pages and bookmarks,', links, 'internal links,', web,'web links,',
          len(local),'distinct pinned Git targets. All text within margins.')


if __name__=='__main__':
    audit()
