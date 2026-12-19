"""The SPEC's public worked example, every line (checks run on every build)."""

import pytest

from app.engine.calc import calculate

from .known_answers import worked_example

CHOICES = {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads", "horizon_shifts": 1}


@pytest.fixture(scope="module")
def result():
    site, fabrics, lines = worked_example()
    return calculate(site, fabrics, lines, CHOICES)


def test_repeats_spreads_and_plies(result):
    assert result["counts"]["spreads"] == 2
    assert [s["plies"] for s in result["spreads"]] == [40, 40]
    assert result["order"]["pieces_cut"] == 4800


def test_fabric_and_rolls(result):
    assert result["spreads"][0]["lay_length_yd"] == pytest.approx(8.0 + 2 / 36)
    assert round(result["bom"]["fabric_yd"], 1) == 644.4
    assert result["bom"]["rolls"] == 5


def test_minutes_by_activity(result):
    m = result["minutes"]
    assert round(m["printing"], 1) == 32.0
    assert m["plotter_handling"] == 6
    assert round(m["spreading"], 2) == 48.35
    assert m["roll_loading"] == 40
    assert round(m["cutting"], 1) == 345.6
    assert round(m["handling"], 2) == 43.99
    assert round(m["crew"], 2) == 483.94
    assert round(m["crew"] / 60, 2) == 8.07


def test_shifts_and_cutting_hours(result):
    c = result["capacity"]
    assert c["crew_hours_per_shift"] == pytest.approx(12.8)
    assert c["plotter_hours_per_shift"] == pytest.approx(12.8)
    assert round(c["shifts"], 4) == 0.6301
    assert round(c["cutting_hours"], 2) == 5.04
    assert c["bottleneck"] == "crew"
    assert round(c["shifts_plotter"], 2) == 0.04
    assert c["past_horizon_hours"] == 0
    assert c["extra_shifts"] == 0
    # The crew is fixed: the result never names another crew size (the owner's rule, Dec 19).
    assert "crew_needed" not in c


def test_capacity_at_46_hours_in_2027(result):
    c = result["capacity"]
    assert c["hours_per_week"] == 46
    assert c["shifts_per_week"] == 5.75
    assert round(c["pieces_per_week"]) == 43800
    assert round(c["plies_per_week"]) == 730
    assert round(c["pieces_per_hour"]) == 952
    assert round(c["plies_per_hour"], 1) == 15.9


def test_capacity_at_40_hours():
    site, fabrics, lines = worked_example(hours_per_week=40)
    c = calculate(site, fabrics, lines, CHOICES)["capacity"]
    assert round(c["pieces_per_week"]) == 38087
    assert round(c["plies_per_week"]) == 635


def test_cost_at_flat_rates(result):
    cost = result["cost"]
    assert round(cost["labor"], 2) == 96.79
    assert round(cost["marker"], 2) == 16.00
    assert round(cost["total"], 2) == 112.79
    assert round(cost["per_piece"], 4) == 0.0235
