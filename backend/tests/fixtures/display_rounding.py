"""The bad pattern on purpose, for the guardian tests/guardians/test_shown_numbers_round_half_up.py: every line below
rounds a number to show it half to even on its binary value. Excluded from the main scan; never imported."""

value = 22.985
shown = [
    round(value, 2),
    f"{value:.2f}",
    f"{value:g}",
    f"{value:,.{2}f}",
    format(value, ".1f"),
    "%.2f" % value,
    "{:.3f}".format(value),
]
