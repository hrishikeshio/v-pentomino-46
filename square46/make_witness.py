"""Generate the Lean lower bound from the checked placement coordinates."""
from pathlib import Path
from witness import read

ROOT = Path(__file__).resolve().parents[1]


def array(entries, width):
    return ',\n'.join('  ' + ', '.join(entries[i:i+width]) for i in range(0, len(entries), width))


def main():
    file = ROOT / 'packing-46-419.txt'
    pieces, occupied = read(file, 419)
    specs = [tuple(map(int, line.split())) for line in file.read_text().splitlines()]
    owners = [419] * (46 * 46)
    for i, piece in enumerate(pieces):
        for x, y in piece:
            assert owners[46*x+y] == 419
            owners[46*x+y] = i
    assert len(occupied) == 2095 and owners.count(419) == 21
    entries = ['(' + ','.join(map(str, t)) + ')' for t in specs]
    source = f'''import PackingArea

/-! A packing of 419 V-pentominoes in a 46 by 46 square.
Hrishikesh Huilgolkar. A. Cibulis posed the square packing problem. -/
namespace VPentominoFortySixLower
open VPackingArea OMA.S_oeis_a214294
set_option maxRecDepth 50000
set_option maxHeartbeats 5000000

private def specs : Array Spec := #[
{array(entries, 5)}]
private def owners : Array ℕ := #[
{array(list(map(str, owners)), 20)}]
private def spec (i : Fin 419) : Spec := specs[i.val]?.getD (0,0,0,0)
private def owner (p : Cell) := owners[46*p.1+p.2]?.getD 419

theorem lower_46 : 419 ≤ a 46 := by
  apply lower_of_specs spec owner
  · decide +kernel
  · decide +kernel

#print axioms lower_46
end VPentominoFortySixLower
'''
    (ROOT / 'Packing46Optimal.lean').write_text(source, encoding='utf-8')


if __name__ == '__main__':
    main()
