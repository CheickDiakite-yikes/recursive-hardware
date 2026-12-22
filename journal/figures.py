"""Draw a standalone vector PDF for each figure, with separate captions."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipInfo, ZipFile, ZIP_DEFLATED

from reportlab.pdfgen.canvas import Canvas

from tools.record import require
from . import paper


class Figures(paper.Paper):
    def __init__(self):
        self.n = 0
        self.captions = []
        self.outputs = {}

    def start(self, *args):
        self.n += 1
        self.drawing = []

    def column(self, *args, **kwargs):
        pass  # text outside the figure

    def text(self, *args, **kwargs):
        self.drawing.append(("text", args, kwargs))

    def box(self, *args, **kwargs):
        self.drawing.append(("box", args, kwargs))

    def rule(self, *args, **kwargs):
        self.drawing.append(("rule", args, kwargs))

    def dot(self, *args, **kwargs):
        self.drawing.append(("dot", args, kwargs))

    def fig(self, y, label, caption, *args):
        number = len(self.outputs)+1
        require(label==f"Figure {number}" and self.drawing[0][0]=="text", "figure order")
        _, top, title, *_ = self.drawing[0][1]
        self.captions.append(f"{label}. {title.rstrip('.')}\n{caption}\n")
        buf = BytesIO()
        bottom = y-14
        self.c = Canvas(buf, pagesize=(520,bottom-top+12), invariant=1, pdfVersion=(1,7))
        self.c.setTitle(title)
        self.c.setAuthor("Anonymous")
        self.c.translate(8-paper.LEFT, bottom+8-792)
        for method, a, kw in self.drawing[1:]:
            getattr(super(),method)(*a,**kw)
        self.c.save()
        self.outputs[f"figure-{number}.pdf"] = buf.getvalue()
        self.drawing = []


def archive():
    f = Figures()
    for section in (paper.opening,paper.task,paper.measured,paper.proof,paper.policy,
                    paper.ready,paper.foresight,paper.deadline):
        section(f)
    require(len(f.outputs)==8, "figure census")
    f.outputs["captions.txt"] = "\n".join(f.captions).encode()
    result = BytesIO()
    with ZipFile(result,"w") as z:
        for name, content in f.outputs.items():
            z.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
    return result.getvalue()


if __name__=="__main__":
    path = Path("output/journal/figures.zip")
    data = archive()
    require(data==archive(), "nondeterministic figures")
    path.write_bytes(data)
    print(path, len(data), "bytes")
