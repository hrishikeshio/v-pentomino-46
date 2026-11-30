# Exactly 419 V-pentominoes fit in the 46-by-46 square

**Hrishikesh Huilgolkar**

This is the side-46 case of the square-packing problem posed by A. Cibulis and recorded as [OEIS A214294](https://oeis.org/A214294).

The coordinate list places 419 disjoint V-pentominoes in the square, covering 2,095 of its 2,116 cells. A 420-piece packing would leave 16 vacancies. A finite search excluded all 862 canonical allocations of those vacancies. Every larger packing would contain a subset of 420 pieces. Zaman's proposed formula gives 420 at this side length. [Illustrated proof](../packing-46.pdf) · [419 placements](../packing-46-419.txt) · [Coordinate checker](witness.py) · [Lean lower bound](../Packing46Optimal.lean) · [Upper-bound proof and reproduction](unrestricted/README.md)

The construction uses four 16-by-16 corner squares, four 14-by-16 arms and a 14-by-14 center. Each corner has four vacant cells, all four arms are fully occupied, and the five central vacancies are at `(17,24)`, `(22,25)`, `(23,25)`, `(26,21)` and `(29,22)` in zero-based board coordinates. The search enumerated compatible physical corners and vacancy-free arms, then allowed five vacancies when matching the arm ends to the central tiles.

A second exhaustive search reproduced all 862 exclusions. Its only SAT remainder reduced to one triple of small-corner footprints. The boundary filters were also regenerated independently, matching all 3,825 files across 92 profiles. [Second-search records](unrestricted/whole-board-replay.jsonl) · [Boundary comparisons](unrestricted/boundary-replay.jsonl) · [Checked SAT certificate](unrestricted/check_example.py)

Each coordinate line gives the lower coordinate of a three-by-three bounding box, followed by two binary orientation indicators. A cell at offset `(u,v)` belongs to the tile when `u == 2*a` or `v == 2*b`. Run the following command from this directory to check the complete placement with Python’s standard library.

```sh
python witness.py
```

Lean 4.33.1 also checked `VPentominoFortySixLower.lower_46` by kernel reduction. Its axiom report contains `propext`, `Classical.choice` and `Quot.sound`. The certificate uses the catalogue's definitions of placement, packing and maximum size. [Lean lower bound](../Packing46Optimal.lean) · [Finite witness theorem](../PackingArea.lean) · [Catalogue module credited to @Timochouk](lean/OMAStatements/S_oeis_a214294.lean)

The maximum under **any nonidentity symmetry of the square is 418**. The witness has 209 pairs of half-turned tiles. The command below checks every pair. The diagonal-reflection proof also gives a uniform bound of at least 24 vacant cells on every square of side 42 or larger with that symmetry. [418 symmetric placements](half-turn-418.txt) · [Proof and replay instructions](SYMMETRY.md)

```sh
python witness.py half-turn-418.txt --count 418 --half-turn
```

Along a side of length 46, the minimum vacancy count in an outer band is four at depths 9 through 19, five at depths 20 through 26, and six at depth 27. Tiles may extend across the band's inner edge. [Band witnesses and certificates](bands/README.md)
