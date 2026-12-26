import Stream
open Stream

/-- Reads lines "p1 r2 p2 r3 p3 ..." (integers, microseconds) and prints the proved model's dead air for each. -/
partial def loop (h : IO.FS.Stream) (o : IO.FS.Stream) : IO Unit := do
  let line ← h.getLine
  if line.isEmpty then return
  let nums := ((line.replace "\n" "").splitOn " ").filterMap String.toInt?
  match nums with
  | p1 :: rest =>
    let rec pairs : List Int → List (Int × Int)
      | r :: p :: more => (r, p) :: pairs more
      | _ => []
    o.putStrLn (toString (deadAir p1 (pairs rest)))
  | [] => o.putStrLn "ERR"
  loop h o

def main : IO Unit := do
  loop (← IO.getStdin) (← IO.getStdout)
