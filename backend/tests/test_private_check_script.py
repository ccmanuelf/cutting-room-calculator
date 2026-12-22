"""scripts/private_check.py on made-up values (Dec 22): a PASS line prints no value; a FAIL line prints the expected
value, the app's value and their difference, so a failing line can be traced in the owner's terminal."""

import importlib.util
import json
from pathlib import Path

from app.engine.calc import calculate
from app.engine.settings import load_seed, values

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("private_check", ROOT / "scripts" / "private_check.py")
private_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(private_check)

# A made-up order and fabric, not the owner's private values.
CHECK = {
    "site_overrides": {"support_crew": 0},
    "fabric": {"max_plies": 40, "roll_length_yd": 100, "width_in": 60, "end_allowance_in": 1,
               "overproduction_pct": None, "relaxation_h": 0, "splice_allowance": False},
    "line": {"no": 1, "item": "Tee", "size": "M", "color": "Navy", "mode": "known", "quantity": 4800,
             "pieces_per_marker": 60, "marker_length_yd": 8.0, "perimeter_in": 72},
    "choices": {"overproduction_allowed": False, "ticketing": "stack", "optimize": "fewest_spreads",
                "horizon_shifts": 1},
}


def run(tmp_path, capsys, expected: dict) -> tuple[bool, list[str]]:
    path = tmp_path / "check-made-up.json"
    path.write_text(json.dumps(CHECK | {"expected": expected}), encoding="utf-8")
    ok = private_check.run_check(path)
    return ok, capsys.readouterr().out.splitlines()


def actual_hours() -> float:
    """The app's cutting hours for the made-up check, worked out the way the script does."""
    site = values(load_seed()["site_profiles"][0]["settings"]) | CHECK["site_overrides"]
    line = CHECK["line"] | {"fabric_type": "Check"}
    return calculate(site, {"Check": CHECK["fabric"]}, [line], CHECK["choices"])["capacity"]["cutting_hours"]


def test_a_pass_prints_no_value(tmp_path, capsys):
    hours = actual_hours()
    ok, lines = run(tmp_path, capsys, {"capacity.cutting_hours": hours})
    assert ok
    assert lines == ["PASS  check-made-up.json  capacity.cutting_hours"]


def test_a_fail_prints_expected_the_apps_value_and_the_difference(tmp_path, capsys):
    hours = actual_hours()
    ok, lines = run(tmp_path, capsys, {"capacity.cutting_hours": 7.3})
    assert not ok
    assert lines == [f"FAIL  check-made-up.json  capacity.cutting_hours  expected 7.3, app {hours:.6g}, "
                     f"difference {hours - 7.3:+.6g}"]
