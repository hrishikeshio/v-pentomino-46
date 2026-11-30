# The half-turn maximum on the 46-by-46 square

**Hrishikesh Huilgolkar**

The largest packing invariant under a rotation of 180 degrees has **418 tiles**. The coordinate witness consists of 209 rotated pairs. A half-turn fixes no cell of this even square. Every tile has five cells, so every invariant packing has an even number of tiles. The unrestricted upper bound is 420. It therefore suffices to exclude a symmetric packing of 420 tiles, which would leave 16 vacancies. [Witness](half-turn-418.txt) · [Coordinate verifier](witness.py) · [Unrestricted upper bounds](../README.md)

## Finite reduction

Take a 16-by-16 square in each corner. The four rectangles between adjacent corner squares have dimensions 14 by 16. A 14-by-14 square remains at the center. Every corner has at least two vacant cells. The verifier establishes this using a nine-by-nine subcorner and enumerating every placement meeting it. Each trial tile either covers the chosen cell or the search designates that cell as vacant. Boundary-crossing tiles may extend two cells past either open edge. [Corner enumerator](core/VRectSignatures.cs)

Opposite corners have equal vacancy counts. Opposite arms also have equal counts. The sum of the four corner counts leaves an even allowance for the arms and center. Any unused central allowance can be added in equal amounts to an opposite pair of arm caps. The actual sum of arm and center vacancies is still checked against its original bound. Enumerating the two corner counts and the two arm caps up to square symmetry gives 14 cases. The program regenerates this list. [Case enumeration](core/prepare.py) · [Replay driver](verify_half.py)

For corners with up to four vacancies the program enumerates all possible footprints outside the corner. It also enumerates tiles meeting two arms without entering a corner. It joins adjacent footprints by a row transfer through the 16 rows of each arm. The transfer records the last two rows protruding into the center and the minimum arm vacancy count for that footprint. Each use of a minimum can only make the search more permissive. [Boundary geometry](core/geometry.py) · [Strip transfer](core/FrontierJoin46.java)

Each candidate uses a pair of opposite corner footprints and the rotated pair of opposite arm ends. In the remaining center, choose an uncovered cell. Branch over every disjoint tile pair related by the half-turn which covers the cell, or leave the cell and its image vacant. At every step the area remaining after placement of tile pairs is a multiple of ten plus the number of vacancies. The program also tests four additive color sums. It explicitly checks that every central V-pentomino has zero sum for every coloring. [Half-turn search](core/HalfTurn46.java) · [Color sums](core/ConservedCenter46.java)

A corner with at least five vacancies initially admits more footprints. The two adjoining arms can choose their unknown boundary words independently, subject to a strip constraint and the four central corner cells. Two cases admit solutions of this relaxation. The first column below lists the four clockwise corner counts. The second gives the four arm caps in the same cyclic order.

| Corner counts | Arm caps | Relaxed corner tuples | Distinct physical corner records |
|---|---|---:|---:|
| 2, 5, 2, 5 | 0, 1, 0, 1 | 7 | 1,686 |
| 3, 5, 3, 5 | 0, 0, 0, 0 | 6 | 36 |

For these two cases, the verifier takes the union of the neighboring side words supplied by all surviving tuples. It generates every physical five-vacancy corner compatible with those words. The early test uses the first 14 rows of each arm. A missing transition rules out every completion of that prefix. The program then restores both actual corner footprints, joins all 16 arm rows, and repeats the symmetric center search. Both lists have zero completions. [Conditional enumeration](core/GroupedFive.cs) · [Arm joins](core/physical.py)

## Reproduction

Python 3.11 or later, NumPy, a Java 17 or later JDK, and PowerShell 7 are required. The one-vacancy width-14 automaton has 17,800,896 states. Its preparation allows the Java process a 32 GiB heap. Use a new working directory on a volume with several gigabytes of free space.

```sh
python witness.py half-turn-418.txt --count 418 --half-turn
python core/prepare.py WORK --half-turn-only
python verify_half.py WORK
```

The preparation step accepts `--shared-corners DIRECTORY` to reuse the same two 16-square raw catalogues as earlier board sizes. It verifies their SHA-256 digests first. The replay also checks that the center solver accepts an instance at the 418-tile allowance. A timeout interrupts the verifier. The final conclusion requires every case to finish.

An independent rebuild reproduced all 17,800,896 states of the one-vacancy automaton, matched 410 corner-profile and arm-allowance files byte for byte, and repeated all fourteen exclusions. Twelve cases ended at the first symmetric center check. The two cases in the table required the physical five-vacancy corner records.
