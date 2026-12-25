"""The bad pattern on purpose, for the guardian tests/guardians/test_workbook_text_goes_through_the_formula_guard.py:
every line below writes text into a workbook cell without exports._cell. Excluded from the main scan; never imported."""

label, title, rows = "=1+2 · Navy", "Fabric", [["=x"]]
ws.cell(3, 2, label).font = body
ws.cell(row=1, column=1, value=title)
header = ws.cell(4, 1, f"{label} · {title}")
ws.cell(5, 1, rows[0][0])
ws.cell(6, 1, 7)  # a number: allowed
ws.cell(7, 1, _cell(label))  # guarded: allowed
