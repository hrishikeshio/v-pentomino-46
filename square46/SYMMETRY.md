# The maximum with square symmetry is 418

**Hrishikesh Huilgolkar**

On the 46-by-46 board, a packing invariant under at least one nonidentity symmetry contains at most **418** V-pentominoes. A packing of 209 half-turn pairs attains this bound. The unrestricted 419-piece packing therefore breaks every square symmetry. [418-piece witness](half-turn-418.txt) · [419-piece witness](../packing-46-419.txt)

The unrestricted upper bound is 420. A quarter-turn-invariant packing is also half-turn invariant, and the exact maximum under a half-turn is 418. It remains to check reflections across a horizontal or vertical axis and across either diagonal. Square rotations conjugate the two axial reflections and the two diagonal reflections. [Unrestricted upper bound](../verify_even_eleven.py) · [Half-turn proof](HALF-TURN.md)

## Horizontal and vertical reflections

Consider the vertical mirror between two columns. A connected tile crossing the mirror contains two neighboring cells which the reflection exchanges. The reflected tile would overlap it. A V has no vertical mirror symmetry, so every tile lies wholly on one side and is paired with its reflected image.

If there were 420 tiles, one 23-by-46 half would have 210 tiles and eight vacancies. Four disjoint 9-by-9 corner squares in the rectangle require at least two vacancies each, by the corner enumeration. All eight vacancies must lie in those four squares. The certificate enumerates every V in the rectangle, requires each cell to belong to exactly one tile or to be a vacancy, and allows at most two vacancies in each corner. The resulting contradiction has 21,918 checked propagation steps. Reflection pairs have even cardinality, which excludes 419 as well. [Formula generator](verify_reflections.py) · [Compressed proof](axial-420.lrat.xz)

## Diagonal reflections

**Every diagonally invariant packing on a square of side 42 or larger leaves at least 24 cells vacant.** Take a 21-by-21 corner fixed by the reflection. Include every orbit of V-pentominoes meeting the corner and lying in the large board. Each tile extends at most two cells past an inner edge of the corner. The finite model allows both rows of overhang without requiring coverage there. Each covered corner cell has exactly one owner, and every overhang cell has at most one owner. A vacancy on the diagonal contributes one to the count. A reflected pair of vacancies contributes two.

The 4,927-variable formula allowing nine vacant cells in this corner is unsatisfiable. A 95-tile reflected patch demonstrates that ten vacancies are attainable with the inner edges open. Every diagonal packing therefore has at least ten vacancies in each of the two corners fixed by the mirror. Two further disjoint 9-by-9 squares at the remaining corners each require two. At side 42 and above, all four squares are disjoint, giving 10 + 10 + 2 + 2 = 24. At side 46, 419 tiles would leave only 21 vacancies. [Corner witness](corner21-control.txt) · [Compressed corner proof](diagonal-corner-21.lrat.xz)

## Reproduction

Run the following commands from this directory. The reflection check uses Python 3 and PowerShell 7. It rebuilds the CNFs, checks their SHA-256 digests, verifies the ten-vacancy corner witness, regenerates the 9-by-9 lower bound, and replays both LRAT certificates using positive propagation hints. [RUP checker](../square33-audit/VCheckRup.cs)

```powershell
python witness.py half-turn-418.txt --count 418 --half-turn
./verify_reflections.ps1 -WorkDirectory ./reflection-work
```

To regenerate the proofs with a CaDiCaL executable supporting textual LRAT, add `-RegenerateWith cadical`. The half-turn upper bound has a separate replay. [Half-turn replay instructions](HALF-TURN.md)
