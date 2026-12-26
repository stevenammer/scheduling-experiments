/-
  Reservation, a deliberately small discrete-time model (Lean core only).

  Assumptions represented here:
  * `W` workers are indistinguishable slots.  A state records only how many
    slots run needed and speculative renders, plus a FIFO-like count of needed
    renders waiting to be admitted.
  * A started render is non-preemptive: the only completion actions remove a
    running render (or replace it immediately with queued needed work).
  * At each admission boundary, needed work is admitted before speculation.
    In particular `startSpec` is disabled while `queuedNeeded > 0`.
  * Durations are natural-number ticks.  For Theorem 2 all already-running
    speculative renders have remaining duration at most `h`.
  * `speculativeDelay` is the *extra* wait after the delay due to needed work
    has been factored out.  Under non-preemptive priority, only renders that
    were speculative and already running at the arrival boundary contribute;
    it is their largest remaining duration.

  This is a slot-counting scheduler model, not a proof about CPU slowdown or
  an implementation's wall-clock timing.
-/
namespace Reservation

structure State where
  runningNeeded : Nat
  runningSpec : Nat
  queuedNeeded : Nat
deriving DecidableEq, Repr

def occupied (s : State) : Nat := s.runningNeeded + s.runningSpec

inductive Action where
  | arriveNeeded
  | finishNeeded
  | finishSpec
  | startSpec
deriving DecidableEq, Repr

/-- One admission/completion boundary.  A completion gives a waiting needed
render the slot immediately, so it cannot be stolen by speculation. -/
def next (W m : Nat) (s : State) : Action → State
  | .arriveNeeded =>
      if occupied s < W then { s with runningNeeded := s.runningNeeded + 1 }
      else { s with queuedNeeded := s.queuedNeeded + 1 }
  | .finishNeeded =>
      if s.runningNeeded = 0 then s
      else if s.queuedNeeded = 0 then { s with runningNeeded := s.runningNeeded - 1 }
      else { s with queuedNeeded := s.queuedNeeded - 1 }
  | .finishSpec =>
      if s.runningSpec = 0 then s
      else if s.queuedNeeded = 0 then { s with runningSpec := s.runningSpec - 1 }
      else { s with runningSpec := s.runningSpec - 1, runningNeeded := s.runningNeeded + 1,
                    queuedNeeded := s.queuedNeeded - 1 }
  | .startSpec =>
      /- Rule R(m): check the state *after* the speculative render starts. -/
      if s.queuedNeeded = 0 ∧ occupied s + 1 ≤ W - m
      then { s with runningSpec := s.runningSpec + 1 }
      else s

inductive Reachable (W m : Nat) : State → Prop where
  | initial : Reachable W m ⟨0, 0, 0⟩
  | step {s : State} : Reachable W m s → (a : Action) → Reachable W m (next W m s a)

/-- Theorem 3.  At every reachable scheduler boundary, speculative workers
are bounded by the unreserved capacity. -/
theorem reservation_invariant (W m : Nat) : ∀ {s : State}, Reachable W m s → s.runningSpec ≤ W - m := by
  intro s hs
  induction hs with
  | initial => simp
  | step hs a ih =>
    cases a with
    | arriveNeeded =>
      simp only [next]
      split <;> exact ih
    | finishNeeded =>
      simp only [next]
      split
      · exact ih
      · split <;> exact ih
    | finishSpec =>
      simp only [next]
      split
      · exact ih
      · split
        · simpa using (Nat.le_trans (Nat.sub_le _ _) ih)
        · simpa using (Nat.le_trans (Nat.sub_le _ _) ih)
    | startSpec =>
      simp only [next]
      split
      · simp_all [occupied] <;> omega
      · simpa using ih

/-- Maximum remaining time among speculative renders already occupying slots. -/
def maxRemaining : List Nat → Nat
  | [] => 0
  | r :: rs => max r (maxRemaining rs)

theorem le_maxRemaining_of_mem (rs : List Nat) : ∀ {r : Nat}, r ∈ rs → r ≤ maxRemaining rs := by
  induction rs with
  | nil => simp
  | cons x xs ih =>
    intro r hr
    simp only [List.mem_cons] at hr
    simp only [maxRemaining]
    rcases hr with h | h
    · subst r; exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih h) (Nat.le_max_right _ _)

/-- The needed-only queueing delay has been subtracted.  With priority, an
unstarted speculative render is never admitted ahead of this needed render,
so the remaining speculative delay is exactly this largest started residual. -/
def speculativeDelay (runningSpecRemaining : List Nat) : Nat := maxRemaining runningSpecRemaining

/-- Theorem 2 (blocking bound): if no started speculative render has more than
`h` ticks remaining, a needed render's extra wait beyond needed renders is at
most `h`. -/
theorem blocking_bound (h : Nat) (runningSpecRemaining : List Nat)
    (bounded : ∀ r ∈ runningSpecRemaining, r ≤ h) : speculativeDelay runningSpecRemaining ≤ h := by
  unfold speculativeDelay
  induction runningSpecRemaining with
  | nil => exact Nat.zero_le _
  | cons r rs ih =>
    simp only [List.mem_cons] at bounded
    simp only [maxRemaining]
    exact Nat.max_le.mpr ⟨bounded r (Or.inl rfl), ih (fun x hx => bounded x (Or.inr hx))⟩

/-! ## Statement mutations, each refuted by a concrete finite schedule. -/

/-- R1's broken policy allows speculative work already queued ahead of a
needed arrival.  Its extra delay is the running residual plus that queued work. -/
def r1Delay (running queuedSpec : List Nat) : Nat :=
  maxRemaining running + queuedSpec.foldl (· + ·) 0

/-- R1 fails: one running and one queued speculative one-tick render delay the
needed render by two ticks although the longest render is one tick. -/
theorem R1_false : ¬ (r1Delay [1] [1] ≤ 1) := by decide

/-- R2's off-by-one guard checks that `m` workers are idle *before* starting
the new speculative render, then starts it. -/
def r2BadStart (W m spec : Nat) : Nat :=
  if spec ≤ W - m then spec + 1 else spec

/-- R2 fails for three workers and one reservation: it admits a third
speculative render, exceeding the allowed two. -/
theorem R2_false : ¬ (r2BadStart 3 1 2 ≤ 3 - 1) := by decide

def averageRemaining (rs : List Nat) : Nat :=
  rs.foldl (· + ·) 0 / rs.length

/-- R3 fails: the average of remaining times 1 and 3 is 2, but a needed
render can be blocked by the three-tick render. -/
theorem R3_false : ¬ (speculativeDelay [1, 3] ≤ averageRemaining [1, 3]) := by decide

#eval r1Delay [1] [1]             -- 2
#eval r2BadStart 3 1 2            -- 3
#eval (speculativeDelay [1, 3], averageRemaining [1, 3]) -- (3, 2)

#print axioms reservation_invariant
#print axioms blocking_bound
#print axioms R1_false
#print axioms R2_false
#print axioms R3_false

end Reservation
