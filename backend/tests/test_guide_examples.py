"""The guide's two examples (frontend/src/guide/examples.json) give the numbers the guide prints, through the app."""

import json
from pathlib import Path

import pytest

from .http_client import ok, profile_id

EXAMPLES = json.loads((Path(__file__).resolve().parents[2] / "frontend/src/guide/examples.json").read_text())


def run(server, name: str) -> dict:
    example = EXAMPLES[name]
    body = {"profile_id": profile_id(server), **example["inputs"]}
    if "one_run" in example:
        body["one_run"] = example["one_run"]
    return ok(server, "POST", "/api/runs", body, status=201)


def test_the_worked_example_in_the_guide(server) -> None:
    expect = EXAMPLES["worked"]["expect"]
    result = run(server, "worked")
    out = result["output"]
    assert out["counts"]["spreads"] == expect["spreads"]
    assert out["counts"]["plies"] == expect["plies"]
    assert round(out["bom"]["fabric_yd"], 1) == expect["fabric_yd"]
    assert out["bom"]["rolls"] == expect["rolls"]
    assert round(out["minutes"]["crew"], 2) == expect["crew_min"]
    assert round(out["capacity"]["days"], 2) == expect["days"]
    assert round(out["capacity"]["pieces_per_week"]) == expect["pieces_per_week"]
    assert round(out["capacity"]["plies_per_week"]) == expect["plies_per_week"]
    assert round(out["cost"]["total"], 2) == expect["total_cost"]
    assert round(out["cost"]["per_piece"], 4) == expect["cost_per_piece"]
    # The 40 maximum plies is a change for this run only, and it is marked on the result.
    assert [(c["scope"], c["name"], c["to"]) for c in result["one_run_changes"]] == [("fabric:Body", "max_plies", 40)]


@pytest.mark.parametrize("field", ["spreads", "plies"])
def test_the_estimate_example_in_the_guide(server, field) -> None:
    expect = EXAMPLES["estimate"]["expect"]
    out = run(server, "estimate")["output"]
    assert out["counts"][field] == expect[field]
    assert out["spreads"][0]["items"][0]["pieces_per_ply"] == expect["pieces_per_ply"]
    assert out["order"]["pieces_cut"] == expect["pieces_cut"]
    assert out["order"]["over"] == 0
