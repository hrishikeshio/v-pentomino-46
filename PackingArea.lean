import OMAStatements.S_oeis_a214294

/-! Area and finite witnesses for the catalogue's V-pentomino packing problem.
Hrishikesh Huilgolkar. The catalogue definition is due to @Timochouk. -/

namespace VPackingArea
open OMA.S_oeis_a214294
abbrev Cell := ℕ × ℕ
abbrev Spec := ℕ × ℕ × ℕ × ℕ
def board (n : ℕ) : Finset Cell := Finset.range n ×ˢ Finset.range n
def uncovered (n : ℕ) (F : Finset (Finset Cell)) := board n \ F.biUnion id
def cells (t : Spec) : Finset Cell := vCells t.1 t.2.1 t.2.2.1 t.2.2.2

theorem placement_subset {s : Finset Cell} {n : ℕ} (hs : s ∈ placements n) : s ⊆ board n := by
  obtain ⟨x,y,a,b,hx,hy,ha,hb,rfl⟩ := hs
  intro p hp
  rcases Finset.mem_union.mp hp with h|h
  · obtain ⟨j,hj,rfl⟩ := Finset.mem_image.mp h
    simp only [Finset.mem_range] at hj
    exact Finset.mem_product.mpr ⟨Finset.mem_range.mpr (by omega),Finset.mem_range.mpr (by omega)⟩
  · obtain ⟨j,hj,rfl⟩ := Finset.mem_image.mp h
    simp only [Finset.mem_range] at hj
    exact Finset.mem_product.mpr ⟨Finset.mem_range.mpr (by omega),Finset.mem_range.mpr (by omega)⟩

theorem placement_card {s : Finset Cell} {n : ℕ} (hs : s ∈ placements n) : s.card=5 := by
  obtain ⟨i,j,a,b,_,_,ha,hb,rfl⟩ := hs
  let e : Cell ↪ Cell := ⟨fun p => (i+p.1,j+p.2), by intro p q h; rcases p with ⟨p1,p2⟩; rcases q with ⟨q1,q2⟩; simpa using h⟩
  have he : vCells i j a b = (vCells 0 0 a b).map e := by
    simp [vCells, Finset.map_eq_image, Finset.image_union, Finset.image_image, e, Function.comp_def]
    rfl
  rw [he, Finset.card_map]
  interval_cases a <;> interval_cases b <;> decide

theorem area {n : ℕ} {F : Finset (Finset Cell)} (hf : IsPacking n F) :
    (uncovered n F).card + 5*F.card = n^2 := by
  have sub : F.biUnion id ⊆ board n := by
    intro p hp
    obtain ⟨s,hs,hm⟩ := Finset.mem_biUnion.mp hp
    exact placement_subset (hf.1 s hs) hm
  have hsum : (F.biUnion id).card=5*F.card := by
    rw [Finset.card_biUnion hf.2]
    calc
      _ = ∑ _ ∈ F, 5 := Finset.sum_congr rfl (fun s hs => placement_card (hf.1 s hs))
      _ = _ := by simp [Nat.mul_comm]
  have h := Finset.card_sdiff_add_card_eq_card sub
  simpa [uncovered, hsum, board, pow_two] using h

theorem packing_subset {n : ℕ} {F T : Finset (Finset Cell)} (h : IsPacking n F) (hs : T ⊆ F) :
    IsPacking n T := by
  exact ⟨fun s ht => h.1 s (hs ht), fun s ht t hu => h.2 (hs ht) (hs hu)⟩

theorem upper_of_excluded {n k : ℕ} (h : ∀ F, IsPacking n F → F.card≠k+1) : a n ≤ k := by
  have hex : ({j : ℕ | ∃ F, IsPacking n F ∧ F.card = j}).Nonempty :=
    ⟨0, ∅, by simp [IsPacking], rfl⟩
  apply csSup_le hex
  rintro j ⟨F,hF,rfl⟩
  by_contra! hbig
  obtain ⟨T,hsub,hsize⟩ := Finset.exists_subset_card_eq hbig
  exact h T (packing_subset hF hsub) hsize

theorem lower_of_specs {n m : ℕ} (spec : Fin m → Spec) (owner : Cell → ℕ)
    (bounds : ∀ i, (spec i).1+3 ≤ n ∧ (spec i).2.1+3 ≤ n ∧
      (spec i).2.2.1 ≤ 1 ∧ (spec i).2.2.2 ≤ 1)
    (mark : ∀ i, ∀ p ∈ cells (spec i), owner p=i.val) : m ≤ a n := by
  let piece := fun i => cells (spec i)
  have legal (i : Fin m) : piece i ∈ placements n :=
    ⟨_,_,_,_,(bounds i).1,(bounds i).2.1,(bounds i).2.2.1,(bounds i).2.2.2,rfl⟩
  have inj : Function.Injective piece := by
    intro i j hij
    have pos := placement_card (legal i)
    obtain ⟨p,hp⟩ := Finset.card_pos.mp (show 0 < (piece i).card by omega)
    have hj : p ∈ piece j := hij ▸ hp
    exact Fin.ext ((mark i p hp).symm.trans (mark j p hj))
  let F : Finset (Finset Cell) := Finset.univ.map ⟨piece, inj⟩
  have hf : IsPacking n F := by
    constructor
    · intro s hs
      obtain ⟨i,_,rfl⟩ := Finset.mem_map.mp hs
      exact legal i
    · intro s hs t ht hst
      obtain ⟨i,_,rfl⟩ := Finset.mem_map.mp hs
      obtain ⟨j,_,rfl⟩ := Finset.mem_map.mp ht
      apply Finset.disjoint_left.mpr
      intro p hi hj
      have hij : i=j := Fin.ext ((mark i p hi).symm.trans (mark j p hj))
      exact hst (congrArg piece hij)
  have bound : BddAbove {k : ℕ | ∃ F : Finset (Finset Cell), IsPacking n F ∧ F.card=k} := by
    refine ⟨n^2, ?_⟩
    rintro k ⟨T, hp, rfl⟩
    have hh := area hp
    omega
  apply le_csSup bound
  exact ⟨F,hf, by simp [F]⟩

#print axioms area
#print axioms upper_of_excluded
#print axioms lower_of_specs
end VPackingArea
