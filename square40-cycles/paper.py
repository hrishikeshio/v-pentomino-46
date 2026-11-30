"""Build the illustrated side-40 note and embed its replay sources."""
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_32 import tile
from make_uniform_paper import Paper, TEAL, INK, MUTED, RUST, hexcolor, register_fonts

TITLE = "Exactly 316 V-pentominoes fit in a 40-by-40 square"
AUTHOR = "Hrishikesh Huilgolkar"


def board(paper, left, bottom, side, size=40, pieces=316, palette=None):
    rows = [tuple(map(int, line.split())) for line in (ROOT / f'packing-{size}-{pieces}.txt').read_text().splitlines()]
    owners = {}
    if palette is None:
        palette = ('#dcebea', '#a8cfc4', '#d8dfc5', '#b7cddb')
    unit = side / size
    paper.rect(left, bottom, side, side, '#fbe3c7')
    for number, (x, y, a, b) in enumerate(rows):
        assert a in (0, 1) and b in (0, 1)
        for i, j in tile(x, y, a, b):
            assert 0 <= i < size and 0 <= j < size and (i, j) not in owners
            owners[i, j] = number
            paper.rect(left + i*unit, bottom + (size-1-j)*unit, unit+.025, unit+.025, palette[2*a+b])
    assert len(rows) == pieces and len(owners) == 5*pieces
    for i in range(size):
        for j in range(size):
            x, y = left + i*unit, bottom + (size-1-j)*unit
            owner = owners.get((i, j))
            if owner is None:
                paper.c.setFillColor(hexcolor(RUST))
                paper.c.circle(x+unit/2, y+unit/2, unit*.22, fill=1, stroke=0)
            if i and owner != owners.get((i-1, j)):
                paper.line(x, y, x, y+unit, '#395557', .48)
            if j and owner != owners.get((i, j-1)):
                paper.line(x, y+unit, x+unit, y+unit, '#395557', .48)
    paper.c.setLineWidth(.9)
    paper.c.setStrokeColor(hexcolor(INK))
    paper.c.rect(left, bottom, side, side, stroke=1, fill=0)


def records(node):
    if isinstance(node, list):
        for child in node:
            yield from records(child)
    if isinstance(node, dict):
        if node.get('outcome') == 'LRAT':
            yield node
        else:
            for child in node.values():
                yield from records(child)


def start_page(p, number):
    if number > 1:
        p.c.showPage()
    p.page = number
    p.text(48, 751, 'V-PENTOMINO PACKINGS', 'SansBold', 8.6, TEAL)
    p.line(48, 741, 564, 741)
    p.line(48, 44, 564, 44)
    p.text(48, 27, AUTHOR, size=8.5, color=MUTED)
    p.c.drawRightString(564, 27, f'{number} / 2')


def draw():
    register_fonts()
    buf = BytesIO()
    p = Paper(buf)
    p.c.setTitle(TITLE)
    p.c.setSubject('A computer-assisted proof for OEIS A214294')
    start_page(p, 1)
    p.text(48, 700, 'How many V tiles fit in a 40 × 40 square?', 'BodyBold', 22)
    p.text(48, 674, AUTHOR, 'SansBold', 11)
    p.text(48, 656, '30 November 2026', size=9, color=MUTED)
    p.block('The answer is <b>316</b>. Each tile covers five little squares. The layout below covers 1,580 of the board’s 1,600 squares. Each orange dot marks one of the 20 left empty.', 630, x=48, width=516, size=11.4, leading=16.5)
    board(p, 94, 154, 424)
    p.block('Turning the whole board one quarter of a turn gives the same layout. The upper bound applies to every layout, including completely asymmetric ones.', 132, x=55, width=502, size=10.5, leading=15)
    p.block('Rahid Zaman’s formula predicts 317 here. A 317-piece layout would have only 15 empty squares. The proof rules out every way of arranging those 15 gaps.', 90, x=55, width=502, size=10.3, leading=14.5, face='SansBold', color=TEAL)
    start_page(p, 2)
    p.text(48, 700, 'Why a 317th tile is impossible', 'BodyBold', 23)
    y = p.block('Imagine cutting a 16-by-16 box from each corner of the board. Any tile can touch at most one of these boxes. The eight cells between neighboring boxes leave room to check how pieces from the two ends can meet.', 673, x=48, width=516, size=11, leading=16)
    unit, left, bottom = 4, 52, y-172
    p.rect(left, bottom, 40*unit, 40*unit, '#c6e2db', INK)
    for x in (0, 24):
        for z in (0, 24):
            p.rect(left+x*unit, bottom+z*unit, 16*unit, 16*unit, '#f0edde', '#849896')
    p.text(235, y-25, 'Count the gaps at the corners', 'SansBold', 12.2, TEAL)
    p.block('Even the outermost 9-by-9 part of each corner needs at least two gaps. A short exhaustive check tries every tile covering an undecided cell, plus the option of leaving it empty. This rules out zero or one gap in that corner.', y-39, x=235, width=318, size=10.6, leading=15.5)
    p.block('With 15 gaps to share, the four corner counts can form 63 different patterns, treating rotations and reflections as equal.', y-119, x=235, width=318, size=10.6, leading=15.5)
    y = p.heading('Check every arrangement between the corners', bottom-14)
    y = p.block('For each corner containing two to four gaps, the search lists the occupied cells that protrude beyond the box. Corner interiors with the same record are interchangeable for testing the rest of the board. Corners with more gaps can be tested directly. Between neighboring corners, a row-by-row check gives a minimum number of gaps. A combination that needs too many is discarded.', y, size=10.5, leading=15)
    y = p.block('For every surviving case, each cell outside the recorded corners must be filled exactly once or counted as a gap. The resulting constraints have no solution. The programs separately check the logical steps establishing each contradiction.', y, size=10.5, leading=15)
    entries = []
    for filename in ('square40-cycles/cases.json', 'square40-wild/cases.json', 'square40-wild/two-cases.json'):
        entries.append(list(records(json.loads((ROOT / filename).read_text()))))
    counts = [len(group) for group in entries]
    steps = sum(row['steps'] for group in entries for row in group)
    y = p.table(y-2, [244, 118, 146], [
        ('Corners with five or more gaps', 'Patterns', 'Logical proof logs'),
        *[(name, str(cases), f'{count:,}') for name, cases, count in zip(('None', 'One', 'Two'), (20,37,6), counts)]
    ], size=9, gap=3.4)
    y = p.block(f'The {sum(counts):,} proof logs contain {steps:,} checked derivations. The attached ZIP includes the layout, source code, verification commands and expected formula fingerprints.', y-3, size=9.3, leading=13.5, face='Sans', color=MUTED)
    p.block('A. Cibulis posed the packing problem. Juris Cernenoks introduced OEIS A214294. Alper Ferudun verified earlier values. Rahid Zaman proposed the formula tested here. <link href="https://oeis.org/A214294" color="#006d69">Original sequence and references.</link>', y, size=9.2, leading=13.5, face='Sans', color=MUTED)
    p.c.save()
    buf.seek(0)
    return buf


def attachments():
    files = [ROOT / name for name in ('packing-40-316.txt', 'check_32.py', 'check_rotational.py', 'verify.py',
             'square33-audit/VRectSignatures.cs', 'square33-audit/VCheckRup.cs',
             'square37-38/encode.py', 'square37-38/v_wide_dfa.py')]
    files.extend((ROOT/'square37-38').glob('*.java'))
    for name in ('square40-cycles', 'square40-wild'):
        files.extend(p for p in (ROOT/name).iterdir() if p.is_file() and p.name != 'paper.py')
    buf = BytesIO()
    with ZipFile(buf, 'w', compression=ZIP_DEFLATED) as z:
        for path in sorted(files):
            z.write(path, path.relative_to(ROOT).as_posix())
    return buf.getvalue()


if __name__ == '__main__':
    writer = PdfWriter(clone_from=PdfReader(draw()))
    writer.add_attachment('side-40-proof.zip', attachments())
    writer.write(str(ROOT/'packing-40.pdf'))
