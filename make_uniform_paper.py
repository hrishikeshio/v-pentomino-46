"""Build the illustrated paper and its attached mathematical replay sources."""

from io import BytesIO
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parent
INK = '#182c32'
TEAL = '#006d69'
MUTED = '#465e64'
PALE = '#e7f3ef'
RUST = '#aa422b'
GRAY = '#c7d4d4'


def register_fonts():
    windows = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    choices = [(windows, ('georgia.ttf', 'georgiab.ttf', 'segoeui.ttf', 'segoeuib.ttf')),
               (Path('/usr/share/fonts/truetype/dejavu'),
                ('DejaVuSerif.ttf', 'DejaVuSerif-Bold.ttf', 'DejaVuSans.ttf', 'DejaVuSans-Bold.ttf'))]
    for directory, names in choices:
        if all((directory/name).is_file() for name in names):
            for face, name in zip(('Body', 'BodyBold', 'Sans', 'SansBold'), names):
                pdfmetrics.registerFont(TTFont(face, directory/name))
            pdfmetrics.registerFontFamily('Body', normal='Body', bold='BodyBold')
            pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='SansBold')
            return
    raise RuntimeError('Install Georgia and Segoe UI or the DejaVu serif and sans families')


def hexcolor(value): return colors.HexColor(value)


class Paper:
    def __init__(self, buffer):
        self.c = Canvas(buffer, pagesize=letter, pageCompression=1)
        self.c.setTitle('Fourteen uncovered cells in square V-pentomino packings')
        self.c.setAuthor('Hrishikesh Huilgolkar')
        self.c.setCreator('Hrishikesh Huilgolkar')
        self.page = 0

    def text(self, x, y, value, face='Sans', size=10, color=INK):
        self.c.setFillColor(hexcolor(color)); self.c.setFont(face, size)
        self.c.drawString(x, y, value)

    def block(self, value, y, x=52, width=508, size=10.5, leading=16, face='Body', color=INK):
        style = ParagraphStyle('body', fontName=face, fontSize=size, leading=leading,
                               textColor=hexcolor(color), splitLongWords=0)
        para = Paragraph(value, style)
        _, height = para.wrap(width, 1000)
        para.drawOn(self.c, x, y-height)
        if y-height < 53: raise ValueError(f'Text overflow on page {self.page}: {value[:60]}')
        return y-height-9

    def line(self, x, y, xx, yy, color=GRAY, thickness=.7):
        self.c.setStrokeColor(hexcolor(color)); self.c.setLineWidth(thickness)
        self.c.line(x, y, xx, yy)

    def rect(self, x, y, w, h, fill, outline=None):
        self.c.setFillColor(hexcolor(fill))
        if outline: self.c.setStrokeColor(hexcolor(outline)); self.c.setLineWidth(.7)
        self.c.rect(x, y, w, h, fill=1, stroke=int(outline is not None))

    def begin(self, heading=None):
        if self.page: self.c.showPage()
        self.page += 1
        self.text(52, 752, 'V-PENTOMINO PACKINGS', 'SansBold', 8.4, TEAL)
        self.line(52, 742, 560, 742)
        self.line(52, 44, 560, 44)
        self.text(52, 28, 'Hrishikesh Huilgolkar', size=8.3, color=MUTED)
        self.c.drawRightString(560, 28, f'{self.page} / 6')
        if heading: self.text(52, 703, heading, 'BodyBold', 23)

    def heading(self, title, y):
        self.text(52, y-13, title, 'SansBold', 13, TEAL)
        return y-23

    def table(self, y, widths, rows, size=9, gap=7):
        for index, row in enumerate(rows):
            texts=[]
            for width, cell in zip(widths, row):
                face = 'SansBold' if index==0 else 'Sans'
                p=Paragraph(cell, ParagraphStyle('cell',fontName=face,fontSize=size,
                            leading=size*1.37,textColor=hexcolor(TEAL if index==0 else INK)))
                _, h=p.wrap(width-2*gap,1000);texts.append((p,h))
            ht=max(h for _,h in texts)+2*gap
            if index==0:self.rect(52,y-ht,sum(widths),ht,PALE)
            self.line(52,y-ht,52+sum(widths),y-ht)
            x=52
            for width,(p,h) in zip(widths,texts):
                p.drawOn(self.c,x+gap,y-gap-h);x+=width
            y-=ht
        if y<53:raise ValueError(f'Table overflow on page {self.page}')
        return y-12

    def packing(self,x,y,side):
        unit=side/32
        tiles=[];occupied=set()
        palette=['#d0e9e2','#e4f1e9','#dce9ec','#eae9d8']
        for number,line in enumerate((ROOT/'packing-32.txt').read_text().splitlines()):
            i,j,a,b=map(int,line.split())
            tile={(i+u,j+v) for u in range(3) for v in range(3) if u==2*a or v==2*b}
            assert len(tile)==5 and not tile&occupied
            assert all(0<=u<32 and 0<=v<32 for u,v in tile)
            tiles.append(tile);occupied.update(tile)
            for u,v in tile:self.rect(x+unit*u,y+unit*(31-v),unit+.05,unit+.05,palette[number%4])
        assert len(tiles)==202 and len(occupied)==1010
        for tile in tiles:
            for u,v in tile:
                l=x+unit*u;b=y+unit*(31-v)
                for du,dv,x0,y0,x1,y1 in ((-1,0,l,b,l,b+unit),(1,0,l+unit,b,l+unit,b+unit),
                                             (0,-1,l,b+unit,l+unit,b+unit),(0,1,l,b,l+unit,b)):
                    if (u+du,v+dv) not in tile:self.line(x0,y0,x1,y1,'#5b7779',.45)
        for u in range(32):
            for v in range(32):
                if (u,v) not in occupied:
                    l=x+unit*u;b=y+unit*(31-v);self.rect(l,b,unit,unit,'#f8d9bd')
                    self.line(l+.20*unit,b+.20*unit,l+.80*unit,b+.80*unit,RUST,1)
                    self.line(l+.20*unit,b+.80*unit,l+.80*unit,b+.20*unit,RUST,1)
        self.c.setStrokeColor(hexcolor(INK));self.c.setLineWidth(.8);self.c.rect(x,y,side,side,stroke=1,fill=0)

    def diagram(self,x,y,side):
        # Draw the 60-square example at its actual 15,12,2 proportions.
        u=side/60
        self.rect(x,y,side,side,'#faf9f5',INK)
        for a,b,w,h in ((15,0,30,12),(15,48,30,12),(0,15,12,30),(48,15,12,30)):
            self.rect(x+a*u,y+b*u,w*u,h*u,'#cfe6e0')
        for k,(a,b) in enumerate(((0,45),(45,45),(45,0),(0,0))):
            self.rect(x+a*u,y+b*u,15*u,15*u,'#7eaca4',INK)
            self.text(x+(a+4)*u,y+(b+5.5)*u,f'C{k}', 'SansBold',11,'#102c2c')
        for a,b,w,h in ((29,0,2,12),(29,48,2,12),(0,29,12,2),(48,29,12,2)):
            self.rect(x+a*u,y+b*u,w*u,h*u,'#c96b47')


def draw(output):
    p=Paper(output)
    p.begin()
    p.text(52,704,'Fourteen uncovered cells', 'BodyBold',32)
    p.text(52,666,'in square V-pentomino packings', 'BodyBold',26)
    p.text(53,637,'Hrishikesh Huilgolkar', 'SansBold',13)
    p.text(53,616,'30 November 2026',size=10,color=MUTED)
    y=p.block('<b>Theorem.</b> Every packing of V-pentominoes in an <i>n</i> by <i>n</i> square leaves at least fourteen cells uncovered when n ≥ 30. An explicit 32 by 32 packing leaves exactly fourteen. The known finite maxima extend the conclusion to every n ≥ 17.',593, size=12,leading=18)
    p.packing(53,y-266,256)
    p.text(328,y-29,'202 tiles', 'BodyBold',20,TEAL)
    p.block('Each outlined piece covers five cells. Crosses mark the fourteen vacancies on the 32 by 32 board.',y-42,x=328,width=226,size=10.5)
    p.text(328,y-133,'Why the bound matters', 'SansBold',12,TEAL)
    p.block('Rahid Zaman proposed an exact formula for the largest packing. Its upper inequality always holds. Side 33 shows that a board can fall short of it.',y-148,x=328,width=226,size=10.5)
    y=p.block('Figure 1. The placement list in the attachment determines every tile and uncovered cell.',y-278,size=9,leading=13,face='Sans',color=MUTED)
    y=p.heading('The three area residues',y-3)
    p.block('Let a(n) be the largest number of tiles. The hole count equals n² − 5a(n). Squares have residues 0, 1 and 4 modulo five, so at least fourteen holes means at least 15, 16 and 14 holes, respectively. Equivalently a(n) ≤ floor((n² − 12)/5). At side 33 the maximum is 214 and the upper bound is 215.',y)

    p.begin('Corners, colors and the packing model')
    y=p.block('A V-pentomino consists of two straight arms of length three sharing one end cell. The four rotations are allowed. We count packings on a square grid with no overlaps and no tile extending beyond the board.',677)
    y=p.heading('Why every corner contributes two holes',y)
    y=p.block('Examine a 9 by 9 board corner, allowing each tile to extend up to two cells past its two inward-facing sides. Pick a core cell still undecided. Try every nonoverlapping tile covering it and, while the budget permits, the alternative of leaving it vacant. Each completion takes one of these branches. The 218-node search has no solution with zero or one vacancy. The four disjoint corners therefore contain at least eight holes in total.',y)
    p.diagram(55,y-194,183)
    p.text(255,y-26,'The protected boundary', 'SansBold',12,TEAL)
    p.block('Dark squares are 15 by 15 corners. Light bands show twelve protected rows or columns. Orange marks two columns reserved for joining at each side. The central area may be ignored when ruling a packing out.',y-38,x=255,width=300,size=10)
    p.block('Figure 2. Boundary regions on a 60 by 60 board. Dimensions are drawn to scale.',y-147,x=255,width=300,size=8.9,leading=13,face='Sans',color=MUTED)
    y=p.heading('Four integer color sums',y-212)
    y=p.block('Let ω² + ω + 1 = 0. Assign the weights (−1)<super>x</super> ω<super>y</super> and ω<super>x</super> (−1)<super>y</super> to the cell (x,y). In the first weight the three cells on a vertical arm sum to zero. The horizontal arm sums to the weight of its shared endpoint. Subtracting the double-counted endpoint gives zero for the tile. Interchanging coordinates proves the second identity. Each weight has two integer coordinates in the basis 1, ω.',y)
    p.block('The holes must carry the color sum of the board. Colors repeat every six rows and every six columns. When both dimensions are multiples of six, the board has weight zero. Corner completions with the same entire occupied overhang also have the same hole color. Their hole counts agree modulo five. Between two and four, this determines the count exactly.',y)

    p.begin('Which finite tests imply the upper bound?')
    y=p.block('Suppose a packing exceeds the proposed upper inequality. Removing tiles gives a packing with exactly the first forbidden hole count in the table. The profiles in each row are tested exhaustively against the corner possibilities and the board color.',677)
    y=p.table(y,[150,62,296],[('Sides n ≥ 30','Holes','Boundary test'),
      ('n ≡ 2, 3 (mod 5)','9','Five rows. Four minimum corners and one exterior hole, or one triple and no exterior hole.'),
      ('Odd multiples of 5','10','Nine rows. A clear side never joins two minimum corners. Only opposite minimum corners and opposite triples can remain.'),
      ('n ≡ 10, 20 (mod 30)','10','Five rows. Compare every required side repair with its available hole count and weight.'),
      ('Odd n ≡ ±1 (mod 5)','11','Nine to twelve rows. Enumerate the corner counts and the allowable colors of required side repairs.'),
      ('n ≡ 4, 14, 16, 26 (mod 30)','11','Nine- and twelve-row strips. Treat one- and two-hole repairs and all four corner orders.'),
      ('6 divides n and n² ≡ 0 or 1 (mod 5)','10 or 11','Simultaneous corner ports and all lengths on pages 4–5. Sides 30 and 36 use separate finite checks.')],size=9.1,gap=5)
    y=p.heading('Why tests over finitely many widths suffice',y)
    y=p.block('At a vertical cut, store the occupied cells in the next two columns. A tile spans three columns. For the next column, enumerate all disjoint tiles starting there, require exact coverage of the protected cells other than the selected holes, and reject every overlap, including the two overhang rows. This gives a deterministic operation on sets of possible states.',y)
    y=p.block('Repeated clear columns eventually repeat the same state set. Checking equality of the complete sets proves periodicity thereafter. In the five-row tests the relevant periods divide six. In a marked strip the marked columns separate clear runs. A long run can be shortened or lengthened by six while preserving both its terminal state set and the colors of all holes. The full replay gives its finite representatives and checks entire periods. For the odd eleven-hole cases the largest width threshold is 97. For the four even classes above it is 101.',y)
    p.block('On side 30 the four 15-square corners partition the board. Three corner-count profiles suffice. On side 36 nine profiles suffice. In both cases the exact-cover formulas for tile and hole variables receive independently replayed contradiction proofs. The side-36 maximum is 256. Methods and commands for each row are included in the attachment.',y)

    p.begin('A boundary test for every larger width')
    y=p.block('Consider first a square of side divisible by six and at least 48. Between two 15-square corners protect the outermost twelve rows and retain two more for tile overhang. A tile meeting this strip and crossing into a corner column necessarily meets the corner. Its occupancy has already been recorded there. The open-corner enumeration gives 655,336 complete overhang masks with at most three holes and 16,002,161 with at most four.',677)
    y=p.heading('Joint corner data and the two-column join',y)
    y=p.block('Keep the two protruding face masks of a corner together. At each side, start from the respective masks at its ends and transfer inward. Leave two meeting columns. Any tile covering either reaches a selected corner or one of the processed portions. Join the incoming masks when their occupancies are disjoint and cover all required cells, allowing precisely the prescribed vacancies.',y)
    yy=y-40
    for x,w,fill in ((54,75,'#7eaca4'),(129,153,'#cfe6e0'),(282,22,'#c96b47'),(304,153,'#cfe6e0'),(457,100,'#7eaca4')):p.rect(x,yy,w,28,fill)
    p.text(64,yy+9,'corner','SansBold',9);p.text(157,yy+9,'left transfer  →','Sans',10);p.text(326,yy+9,'←  right transfer','Sans',10);p.text(479,yy+9,'corner','SansBold',9)
    y=p.block('Figure 3. The orange region represents the two reserved columns. Joining includes marks in either column.',yy-8,size=9,leading=13,face='Sans',color=MUTED)
    y=p.heading('One calculation covers infinitely many lengths',y-3)
    y=p.block('The two processed lengths sum to n − 32. Each can be chosen from 8, 14, 20, …, since n − 32 is at least 16 and is 4 modulo six. Allow all eight half-strips to choose their lengths independently. Every physical board has an allowed choice, so a failed test still excludes every physical board.',y)
    y=p.block('Keep state sets separately for zero holes, one hole of each required weight, and two holes of the required joint weight. The one-column transition distributes over unions in these components. Start with the tuple U after eight columns. If F is the next six-column transition, repeatedly take the componentwise union of U with F(U). Colors have period six. After j updates the tuple is the union for lengths 8 through 8 + 6j in steps of six. The finite sets grow monotonically until a fixed point is reached. That tuple covers every allowed length.',y)
    p.block('The calculation tries both holes in one column when appropriate, one in each half, either or both in the join, and all remaining placements. It then checks four corner choices simultaneously around the board. The same construction applies to a rectangle when both dimensions are multiples of six and at least 48.',y)

    p.begin('Eliminating every eleven-hole profile')
    y=p.block('Reserve two holes per corner. The remaining three can lie in any of four corners, four protected sides or the interior. There are 165 ordered count profiles, or 31 up to rotations and reflections. Burnside’s count is (165 + 2 + 5 + 4 × 19)/8. The following groups exhaust them.',677)
    y=p.table(y,[106,65,337],[('Corner counts','Exterior','Necessary condition checked'),
      ('2, 2, 2, 2','3','Three consecutive clear sides cannot join four minimum corners. Test two distinct marked sides plus an unrestricted hole, three marked sides, or a double and a single.'),
      ('3, 2, 2, 2','2','The three minimum corners cannot have two clear connections and two clear outward half-strips. Test one mark plus a free hole, a double, and two separate marks.'),
      ('4, 2, 2, 2','1','Test a side touching the quadruple or joining two minimum corners. In the first case the mark must lie in the minimum corner’s half, by the three-corner obstruction.'),
      ('5, 2, 2, 2','0','The three minimum corners violate the same clear-path obstruction.'),
      ('2, 2, 3, 3 or 2, 3, 2, 3','1','Try a free hole and each possible type of single marked side.'),
      ('4, 3, 2, 2 or 4, 2, 3, 2','0','All four corner masks must join with total weight zero.'),
      ('2, 3, 3, 3','0','All four corner masks must join with total weight zero.')],size=8.9,gap=5)
    y=p.heading('The two largest marked checks',y)
    y=p.block('With one marked side, joining the other three sides first leaves 0, 36, 9, 0, 0 and 0 color-compatible port groups in the six edge types. None completes the marked side. With one triple corner and two distinct marked sides, each of four arrangements has 56,562 color-compatible choices. Joining the three minimum corners leaves 354, 353, 0 and 333 of them. None fits the triple corner.',y)
    p.block('These exclusions settle sides 6 and 24 modulo 30 above 47. The only smaller required side for the new theorem is 36. The all-length test also rejects ten holes. Eight and nine violate the clear-corner obstructions. Hence every rectangle with both sides divisible by six and at least 48 leaves at least twelve holes. For squares the area residues sharpen twelve to fourteen.',y)

    p.begin('Replaying the proof and its sharp example')
    y=p.block('The PDF attachment <b>uniform-bound-sources.zip</b> contains the verification programs, data, side-32 coordinates and an ordered reproduction guide. Open the attachment pane in a PDF reader or extract it with <font name="Sans">pdfdetach -saveall uniform-bound.pdf</font>. Unzip it and follow <b>UniformReplay.md</b>. The computational upper bound is obtained from exhaustive finite transitions and independently replayed SAT refutations.',677)
    y=p.table(y,[168,340],[('What to check','Where to start in the attachment'),('The 202-tile sharp example','check_32.py and packing-32.txt. Figure 1 is drawn from these same coordinates.'),('Finite corners and the first residue classes','verify.py, verify_eleven.py and verify_even_eleven.py. The --rebuild option regenerates the saved corner patterns.'),('All larger multiples of six','annulus_widths.py and verify_annulus_eleven.py. Generate both catalogues with VRectSignatures.cs and run the nine groups listed in UniformReplay.md.'),('The finite boards 30 and 36','annulus30.py, square36/verify.ps1 and VCheckRup.cs. CaDiCaL supplies textual proofs, and the checker derives the empty clause from each generated input formula.'),('The arithmetic in Lean','PackingArea.lean and UniformArithmetic.lean, with the catalogue definitions. Lean 4.33.1 reported only propext, Classical.choice and Quot.sound for the equivalence theorem.')],size=9.0,gap=5)
    y=p.heading('Original problem, data and attribution',y)
    y=p.block('A. Cibulis posed the packing problem. His “Equal Pentominoes on the Chessboard” appeared in <i>In the World of Mathematics</i> 4(3), 80–85 (1998). Juris Cernenoks introduced OEIS A214294 in 2012. Rahid Zaman proposed the formula on 20 October 2026 and supplied the terms for sides 21–31. The entry credits Alper Ferudun’s SAT checks for that range. The deduction for sides 17–29 uses the tabulated maxima. The proof above establishes the upper bound independently for all sides at least 30.',y,size=10.0,leading=15)
    y=p.block('<link href="https://oeis.org/A214294" color="#006d69">OEIS A214294</link>  ·  <link href="https://raw.githubusercontent.com/oeis/oeisdata/main/seq/A214/A214294.seq" color="#006d69">Editable sequence record and credits</link>  ·  <link href="https://github.com/arminbiere/cadical/releases/tag/rel-2.1.2" color="#006d69">CaDiCaL 2.1.2</link>',y,size=9.1,leading=13,face='Sans')
    p.block('Timochouk formalized the catalogue statement. The included companion paper gives the independent exact value at side 33. The universal inequality proved here leaves open which larger sides attain their individual upper bounds.',y,size=9.5,leading=14)
    p.c.save()


def main():
    register_fonts()
    files = ['UniformReplay.md','UniformBound.md','Annulus.md','README.md','verify.py','verify_eleven.py',
        'verify_even_eleven.py','verify_annulus.py','annulus_widths.py','verify_annulus_eleven.py',
        'annulus30.py','check_32.py','packing-32.txt','packing-36.txt','PackingArea.lean',
        'UniformArithmetic.lean','Packing32.lean','Packing36.lean','corner-patterns-15.u32.gz',
        'square33-whole/board.py','square33-audit/VRectSignatures.cs','square33-audit/VCheckRup.cs',
        'square36/check.py','square36/formulas.json','square36/verify.ps1','square36/README.md',
        'counterexample-33.pdf','packing-32.pdf','square33-audit/README.md','make_uniform_paper.py']
    archive=BytesIO()
    with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
        for path in files:z.write(ROOT/path,path)
    original=BytesIO();draw(original);original.seek(0)
    writer=PdfWriter(clone_from=PdfReader(original))
    writer.add_attachment('uniform-bound-sources.zip',archive.getvalue())
    with (ROOT/'uniform-bound.pdf').open('wb') as out:writer.write(out)


if __name__=='__main__': main()
