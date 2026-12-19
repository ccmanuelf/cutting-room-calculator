# Judgment log

What reviews changed (CLAUDE.md, *Judgment log*).

- **2026-12-17 — Both tie-breaks find the fewest spreads; option labels say what they do** (pull request 1)
  - Produced: the estimate-mode group search climbed from one starting plan, and the run choice was labelled "Fewest spreads" or "Shortest lays".
  - Wrong: on a published five-size order, "Fewest spreads" stopped at 4 spreads while "Shortest lays" found 3, with the same fabric per piece. Both choices rank spreads first, so the label promised what the search did not deliver; and the choice only breaks ties, which neither label said.
  - Caught by: a test against published cut-order studies, run before the owner's own test.
  - Decision: "Wording plus search fix (your pick): the app then finds the fewest spreads it promises, and the checks get rerun."

- **2026-12-19 — Four fixes from the owner's test of the page** (pull request 1)
  - Produced: Run again rebuilt the order without its one-run changes; the planning horizon took 0; the read-only
    settings list rounded each value to two decimals; the guide printed its worked example's fabric as 644.40.
  - Wrong: a rerun gave a different answer from the run it repeated; a horizon of 0 shifts has no meaning; 0.3627 min
    per ply showed as 0.36, which a reader would take as the setting; the page showed 644.44 for the same fabric.
  - Caught by: the owner, testing the page on Dec 17.
  - Decision: "Approved, start both" (the owner's go-ahead on Dec 19 for the rebuild that carries the four fixes, each
    now with its test: `test_api.py` for the first three on the backend, `units-format.test.ts` for the exact value on
    the page, and `test_guide.py`, which reads every number in the guide from its own text and checks it against the
    app).
