# Judgment log

What reviews changed (CLAUDE.md, *Judgment log*).

- **2026-12-17 — Both tie-breaks find the fewest spreads; option labels say what they do** (pull request 1)
  - Produced: the estimate-mode group search climbed from one starting plan, and the run choice was labelled "Fewest spreads" or "Shortest lays".
  - Wrong: on a published five-size order, "Fewest spreads" stopped at 4 spreads while "Shortest lays" found 3, with the same fabric per piece. Both choices rank spreads first, so the label promised what the search did not deliver; and the choice only breaks ties, which neither label said.
  - Caught by: a test against published cut-order studies, run before the owner's own test.
  - Decision: "Wording plus search fix (your pick): the app then finds the fewest spreads it promises, and the checks get rerun."
