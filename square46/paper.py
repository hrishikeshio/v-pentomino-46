"""Print the optimal side-46 packing and attach the coordinate and verification sources."""
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from pypdf import PdfReader, PdfWriter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'square40-cycles'), str(ROOT)]
from paper import board, start_page
from make_uniform_paper import MUTED, TEAL, Paper, register_fonts

AUTHOR = 'Hrishikesh Huilgolkar'
TITLE = 'Exactly 419 V-pentominoes fit in a 46-by-46 square'


def draw():
    register_fonts(); result = BytesIO(); p = Paper(result)
    p.c.setTitle(TITLE); p.c.setAuthor(AUTHOR)
    start_page(p,1)
    p.text(48,704,'The 46 × 46 square holds 419 tiles','BodyBold',24)
    p.text(48,677,AUTHOR,'SansBold',11)
    p.block('Each outlined V covers five cells. The 419 pieces cover 2,095 cells. Orange dots mark the 21 vacancies.',649)
    board(p,90,155,432,size=46,pieces=419)
    p.block('Each 16 × 16 corner contains four vacancies. Five more lie in the central 14 × 14 square. All four rectangles between neighboring corners are fully occupied.',130)
    p.block('A. Cibulis posed the problem. Juris Cernenoks introduced OEIS A214294. Rahid Zaman’s conjectured formula gives 420 at side 46.',78,size=9,leading=12,face='Sans',color=MUTED)
    start_page(p,2)
    p.text(48,704,'Why a 420th tile cannot fit','BodyBold',24)
    y=p.block('A 420-piece packing would leave 16 of the board’s 2,116 cells vacant. The proof distributes those vacancies among four corners, four outer rectangles and the center.',668)
    y=p.heading('Count the possible corners',y-8)
    y=p.block('Even when pieces can protrude across both inner edges, each nine-cell-wide corner needs at least two vacancies. Enumerating the four larger corner counts up to square symmetry gives 92 profiles. Allowing the rectangles to share the remaining vacancy budget gives 862 cases.',y)
    y=p.table(y-7,[253,118,135],[['Corners with at least five vacancies','Corner profiles','Allocation cases'],['None','21','474'],['One','54','354'],['Two','17','34'],['Total','92','862']],size=9.2,gap=5)
    y=p.heading('Join the outer rectangles to the center',y-9)
    y=p.block('A V spans three rows. Once a rectangle is filled up to a row, its next two rows record every occupied cell that can affect the next placement. The search joins the four rectangle ends to the corner footprints and tries every remaining legal tile or vacancy in the center.',y)
    y=p.heading('Resolve the larger corners',y-6)
    y=p.block('For a corner with five or more vacancies, first allow its sides to vary independently subject to local tile rules and area modulo five. If a completion survives, fix its small-corner footprints and tile the rest geometrically. An independent checker refuted the three residual formulas from the first search in 2,311,403 clause additions. For one 2,2,3,5 case, a second search reduced 187,690 boundary cycles to a single triple of corner footprints.',y)
    y=p.block('A second exhaustive search reproduced all 862 exclusions. Any larger packing would contain 420 pieces as a subset. The construction on page one therefore attains the maximum.',y-8)
    p.block('The attached ZIP contains the coordinates, the Lean lower bound, the case manifest and the upper-bound verifier. Reproduction instructions are in square46/unrestricted/README.md.',y-7,size=9,leading=12,face='Sans',color=MUTED)
    p.c.save(); return result.getvalue()


def main():
    allowed={'.py','.cs','.java','.lean','.md','.json','.jsonl','.txt','.xz','.ps1'}
    files={f for f in HERE.rglob('*') if f.is_file() and f.suffix in allowed and '__pycache__' not in f.parts}
    files.update(ROOT/name for name in ('packing-46-419.txt','Packing46Optimal.lean','PackingArea.lean','verify.py','check_32.py','make_uniform_paper.py','square40-cycles/paper.py','square35-diagonal/check.py','square33-audit/VCheckRup.cs'))
    archive=BytesIO()
    with ZipFile(archive,'w',compression=ZIP_DEFLATED)as zipped:
        for file in sorted(files):zipped.write(file,file.relative_to(ROOT).as_posix())
    pdf=PdfWriter(clone_from=PdfReader(BytesIO(draw())))
    pdf.add_metadata({'/Title':TITLE,'/Author':AUTHOR,'/Subject':'OEIS A214294 and optimal finite polyomino packing'})
    pdf.add_attachment('square-46-packing-and-proof.zip',archive.getvalue())
    pdf.write(ROOT/'packing-46.pdf')


if __name__=='__main__':main()
