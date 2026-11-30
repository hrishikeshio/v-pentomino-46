import Mathlib

/-!
# OEIS A214294: the maximum number of V-pentominoes packed in an n X n square

Source: https://oeis.org/A214294
Credit: @Timochouk

A214294(n) (offset 1) is the largest number of V-pentominoes that can be placed, without
overlapping, on the cells of an `n X n` square board. The problem was proposed by A. Cibulis.
The values start `0, 0, 1, 2, 4, 6, 8, 12, 14, 18, 22, 27, 32, …`. The entry records the
conjecture (Rahid Zaman, Oct 20 2026)

  `a(n) = floor((n^2 - 12) / 5)` for `n >= 17`.

Conventions. The cells of the board are the pairs `(r, c)` with `r, c < n`. A V-pentomino is
the shape made of two arms of length `3` that share their corner cell (five cells in all). Every
placement on the board lies in some `3 X 3` block of cells `i ≤ r < i + 3`, `j ≤ c < j + 3`,
and is the full row and the full column of that block through one of its four corners. Its
four rotations correspond to the four corners, and its reflections give the same four shapes,
so this lists every placement. A packing is a set of placements whose cell sets are pairwise
disjoint, and `a n` is the largest size of a packing. Such sizes are at most `n ^ 2 / 5`, so the
supremum below is a maximum. These definitions give `0, 0, 1, 2, 4, 6, 8` for `n = 1, …, 7`,
as in the entry (checked by an exhaustive search).

For `n ≥ 17` we have `n ^ 2 ≥ 12`, so `(n ^ 2 - 12) / 5` in `ℕ` is the floor in the conjecture.
This file only states the conjecture; it proves nothing.
-/

namespace OMA.S_oeis_a214294

/-- The V-pentomino inside the `3 X 3` block with top-left cell `(i, j)` whose corner is the
cell `(i + 2 * a, j + 2 * b)` of that block (`a, b ∈ {0, 1}`): the block's row through the
corner together with the block's column through the corner. -/
def vCells (i j a b : ℕ) : Finset (ℕ × ℕ) :=
  (Finset.range 3).image (fun k => (i + 2 * a, j + k)) ∪
    (Finset.range 3).image (fun k => (i + k, j + 2 * b))

/-- The V-pentominoes that fit on the `n X n` board (cells `(r, c)` with `r, c < n`). -/
def placements (n : ℕ) : Set (Finset (ℕ × ℕ)) :=
  {s | ∃ i j a b : ℕ, i + 3 ≤ n ∧ j + 3 ≤ n ∧ a ≤ 1 ∧ b ≤ 1 ∧ s = vCells i j a b}

/-- A packing of the `n X n` board: placements with pairwise disjoint cell sets. -/
def IsPacking (n : ℕ) (F : Finset (Finset (ℕ × ℕ))) : Prop :=
  (∀ s ∈ F, s ∈ placements n) ∧ (F : Set (Finset (ℕ × ℕ))).PairwiseDisjoint id

/-- A214294(n): the maximum number of V-pentominoes in a packing of the `n X n` board. -/
noncomputable def a (n : ℕ) : ℕ :=
  sSup {k : ℕ | ∃ F : Finset (Finset (ℕ × ℕ)), IsPacking n F ∧ F.card = k}

/-- The conjecture recorded in A214294: `a(n) = floor((n ^ 2 - 12) / 5)` for `n ≥ 17`. -/
theorem main : ∀ n : ℕ, 17 ≤ n → a n = (n ^ 2 - 12) / 5 := by
  sorry

end OMA.S_oeis_a214294
