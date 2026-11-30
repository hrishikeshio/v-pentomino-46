# Exactly 419 V-pentominoes fit in a 46 × 46 square

**Hrishikesh Huilgolkar**

A V-pentomino has two arms of three cells meeting in one cell. The coordinate construction places 419 disjoint copies on the board. They cover 2,095 of its 2,116 cells. A packing of 420 pieces would leave 16 vacancies, and an exhaustive finite calculation excludes every allocation of those vacancies. Any larger packing would contain a 420-piece subset. [Illustrated proof and verified construction](packing-46.pdf) · [419 tile coordinates](packing-46-419.txt) · [Proof details](square46/unrestricted/README.md)

A. Cibulis posed the square-packing problem. Juris Cernenoks introduced OEIS A214294. Rahid Zaman proposed a formula that gives 420 for side 46. The Open Math Agents statement credits `@Timochouk` for its Lean definitions. [OEIS A214294](https://oeis.org/A214294) · [Preserved catalogue statement and attribution](square46/lean/OMAStatements/S_oeis_a214294.lean)

## Verify the construction and recorded searches

Run these commands from the repository root with Python 3.11 or later. The manifest checker verifies the deposited file digests. The coordinate checker tests every tile against the board and the other tiles. The case audit independently enumerates the symmetry orbits and verifies coverage of both searches and the boundary comparisons. The last command also needs PowerShell 7 on `PATH`. It reconstructs the compressed physical remainder and checks 74,428 positive-hint clause additions through the empty clause.

```sh
python check_manifest.py
python square46/witness.py
python square46/unrestricted/check_first_pass.py --replay square46/unrestricted/whole-board-replay.jsonl
python square46/unrestricted/check_example.py
```

Both searches excluded all 862 canonical cases. The second used direct central tiling in 432 cases and tiling after conditioning larger corners in 13. It excluded 328 by finding no compatible triple of small-corner footprints. In one case a single triple remained and the physical remainder was refuted by SAT. The other 88 cases closed during the boundary filters and rectangle joins. Regenerating the boundary data matched 3,825 files across all 92 corner profiles. The first search's three SAT calls have separate, independently checked LRAT derivations totaling 2,311,403 clause additions. [Second-search records](square46/unrestricted/whole-board-replay.jsonl) · [Boundary digests](square46/unrestricted/boundary-replay.jsonl) · [First-search SAT digests](square46/unrestricted/sat-replay.jsonl)

## Regenerate the upper bound

Install NumPy, a Java 17 or later JDK, PowerShell 7 (`pwsh`), and CaDiCaL with textual LRAT support. The verification used Python 3.13.15, NumPy 2.5.5, OpenJDK 17.0.20.1, PowerShell 7.6.9 and CaDiCaL 2.1.2. The commands below use these tools through `PATH`. Run without Python's `-O` option so the assertions remain active.

Choose a fresh work directory. The persistent tables exceed 9 GB before the raw corner catalogues and transient files are counted. The largest Java preparation step allows a 32 GiB heap. `--workers` controls concurrent case verification and defaults to one. Completed rows can be resumed with `--resume` and the same `--results` path. A timeout leaves that case open.

```sh
python square46/core/prepare.py review-work/tables
python square46/unrestricted/replay.py review-work/tables --compile --solver cadical --results replay.jsonl
python square46/unrestricted/check_first_pass.py --replay replay.jsonl
python square46/unrestricted/controls.py review-work/tables --solver cadical
python square46/unrestricted/check_sat_cases.py review-work/tables --solver cadical
pwsh -NoProfile -File square46/bands/replay.ps1 -WorkDirectory review-work/bands
```

To reproduce only the case with a nonempty projection, use `--case 2235-2011` in the second command after the table preparation. To reproduce the independent comparison of the boundary tables, see the instructions for `check_prefixes.py`. Additional certificates show that imposing any nonidentity symmetry reduces the maximum to 418. [Unrestricted verification guide](square46/unrestricted/README.md) · [Boundary-band proofs](square46/bands/README.md) · [Symmetry results](square46/SYMMETRY.md)

## Check the Lean lower bound

With Elan and Git installed, run the following commands from the repository root. The toolchain file selects Lean 4.33.1, and the Lake manifest pins Mathlib and every transitive package. The cache download supplies precompiled Mathlib dependencies. Lake builds the three local modules from the source files in this repository.

```sh
lake exe cache get
lake build Packing46Optimal
```

The theorem `VPentominoFortySixLower.lower_46` states `419 ≤ a 46`. Lean prints the axioms `propext`, `Classical.choice` and `Quot.sound`. The preserved catalogue file also contains a `sorry` for the historical conjecture, and Lean emits a warning when compiling it. The axiom report for `lower_46` contains no `sorryAx`. The exhaustive upper bound is verified by the finite programs above. [Lean certificate](Packing46Optimal.lean) · [Finite packing lemma](PackingArea.lean) · [Pinned dependencies](lake-manifest.json)

The PDF contains its original 86-file source attachment. This repository also supplies the Lake project, dependency lock, and the earlier even-board support files linked by the symmetry notes. Those notes use the preliminary bound of 420 in their independent symmetry argument. The unrestricted verifier establishes the exact bound of 419. [Side-46 notes](square46/README.md)
