"""Team mode, through the real server: sign-in, the four roles, and what each may see and do."""

import csv
import io

import pytest
from openpyxl import load_workbook

from .http_client import WORKED_LINE, call, ok, profile_id, worked_profile

PASSWORD = "a-long-test-password"
COST_WORDS = ("rate", "cost", "$", "labor", "112.79")


@pytest.fixture(scope="module")
def tokens(server) -> dict[str, str]:
    ok(server, "POST", "/api/mode", {"mode": "team", "admin": {"username": "admin1", "password": PASSWORD}})
    out = {"Admin": ok(server, "POST", "/api/login", {"username": "admin1", "password": PASSWORD})["token"]}
    for role in ("PowerUser", "Creator", "Reader"):
        name = role.lower() + "1"
        ok(server, "POST", "/api/users", {"username": name, "password": PASSWORD, "role": role},
           token=out["Admin"], status=201)
        out[role] = ok(server, "POST", "/api/login", {"username": name, "password": PASSWORD})["token"]
    worked_profile(server, profile_id(server, token=out["Admin"]), token=out["Admin"])
    return out


@pytest.fixture(scope="module")
def admin_run(server, tokens) -> dict:
    pid = worked_profile(server, profile_id(server, token=tokens["Admin"]), token=tokens["Admin"])
    return ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Team run", "lines": [WORKED_LINE]},
              token=tokens["Admin"], status=201)


def test_team_mode_asks_everyone_to_sign_in(server, tokens) -> None:
    code, _, data = call(server, "GET", "/api/profiles")
    assert code == 401
    assert data["detail"] == "Sign in to continue"
    info = ok(server, "GET", "/api/session")
    assert info["mode"] == "team" and info["signed_in"] is False


def test_a_wrong_password_is_refused(server, tokens) -> None:
    code, _, _ = call(server, "POST", "/api/login", {"username": "creator1", "password": "wrong-password-here"})
    assert code == 401


@pytest.mark.parametrize("role", ["Reader", "Creator"])
def test_everyday_roles_see_no_rate_or_cost_setting(server, tokens, role) -> None:
    pid = profile_id(server, token=tokens[role])
    view = ok(server, "GET", f"/api/profiles/{pid}/settings", token=tokens[role])
    assert view["editable"] is False
    assert not [k for k in view["settings"] if k.startswith("rate_") or "cost" in k]
    assert "crew" in view["settings"]


@pytest.mark.parametrize("role", ["PowerUser", "Admin"])
def test_configurators_see_rates_and_may_edit(server, tokens, role) -> None:
    pid = profile_id(server, token=tokens[role])
    view = ok(server, "GET", f"/api/profiles/{pid}/settings", token=tokens[role])
    assert view["editable"] is True
    assert "rate_spreading" in view["settings"] and "marker_cost_per_yd" in view["settings"]


@pytest.mark.parametrize("role", ["Reader", "Creator"])
def test_everyday_roles_cannot_save_settings(server, tokens, role) -> None:
    pid = profile_id(server, token=tokens[role])
    code, _, _ = call(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"crew": 4}}, token=tokens[role])
    assert code == 403


def test_a_reader_cannot_run_but_can_view_a_saved_result(server, tokens, admin_run) -> None:
    pid = profile_id(server, token=tokens["Reader"])
    code, _, _ = call(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE]}, token=tokens["Reader"])
    assert code == 403
    seen = ok(server, "GET", f"/api/runs/{admin_run['id']}", token=tokens["Reader"])
    assert "cost" not in seen["output"]
    assert seen["shows_cost"] is False
    assert round(seen["output"]["capacity"]["pieces_per_week"]) == 48846


def test_a_creator_runs_with_run_choices_only(server, tokens) -> None:
    pid = profile_id(server, token=tokens["Creator"])
    result = ok(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE],
                                              "choices": {"ticketing": "piece", "horizon_days": 5}},
                token=tokens["Creator"], status=201)
    assert "cost" not in result["output"]
    assert result["created_by"] == "creator1"
    assert any("per piece" in f.lower() for f in result["output"]["flags"])
    for body in ({"one_run": {"site": {"crew": 4}}},
                 {"lines": [dict(WORKED_LINE, overproduction_pct=5)]}):
        code, _, _ = call(server, "POST", "/api/runs", {"profile_id": pid, "lines": [WORKED_LINE]} | body,
                          token=tokens["Creator"])
        assert code == 403


def test_last_inputs_are_kept_per_person(server, tokens) -> None:
    pid = profile_id(server, token=tokens["Creator"])
    ok(server, "POST", "/api/runs", {"profile_id": pid, "name": "Creator order", "lines": [WORKED_LINE]},
       token=tokens["Creator"], status=201)
    assert ok(server, "GET", "/api/last-inputs", token=tokens["Creator"])["name"] == "Creator order"
    assert ok(server, "GET", "/api/last-inputs", token=tokens["Reader"]) == {}


@pytest.mark.parametrize("kind", ["csv", "xlsx", "json"])
def test_an_everyday_export_carries_no_rate_or_cost(server, tokens, admin_run, kind) -> None:
    code, _, raw = call(server, "GET", f"/api/runs/{admin_run['id']}/export/{kind}", token=tokens["Creator"])
    assert code == 200
    if kind == "xlsx":
        book = load_workbook(io.BytesIO(raw))
        assert "Cost" not in book.sheetnames
        text = " ".join(str(c) for ws in book for row in ws.iter_rows(values_only=True) for c in row).lower()
    elif kind == "csv":
        text = raw.decode().lower()
        assert "48846" in text
    else:
        import json
        text = json.dumps(raw).lower()
    for word in COST_WORDS:
        assert word not in text


def test_an_everyday_pdf_has_no_cost_table(server, tokens, admin_run) -> None:
    code, _, raw = call(server, "GET", f"/api/runs/{admin_run['id']}/export/pdf", token=tokens["Creator"])
    assert code == 200 and raw.startswith(b"%PDF")
    admin_code, _, admin_raw = call(server, "GET", f"/api/runs/{admin_run['id']}/export/pdf", token=tokens["Admin"])
    assert admin_code == 200 and len(admin_raw) > len(raw)


def test_a_poweruser_export_carries_cost(server, tokens, admin_run) -> None:
    code, _, raw = call(server, "GET", f"/api/runs/{admin_run['id']}/export/csv", token=tokens["PowerUser"])
    assert code == 200
    assert ["Total", "112.79", "$"] in list(csv.reader(io.StringIO(raw.decode())))


def test_a_cost_change_is_hidden_from_everyday_version_notes(server, tokens) -> None:
    pid = profile_id(server, "Site B", token=tokens["PowerUser"])
    ok(server, "PUT", f"/api/profiles/{pid}/settings", {"settings": {"rate_cutting": 13, "crew": 3}},
       token=tokens["PowerUser"])
    admin_note = ok(server, "GET", f"/api/profiles/{pid}/versions", token=tokens["Admin"])[0]["note"]
    creator_note = ok(server, "GET", f"/api/profiles/{pid}/versions", token=tokens["Creator"])[0]["note"]
    assert "Cutting crew" in admin_note and "rate" in admin_note.lower()
    assert "Cutting crew" in creator_note and "rate" not in creator_note.lower()


def test_only_an_admin_manages_accounts(server, tokens) -> None:
    for role in ("PowerUser", "Creator", "Reader"):
        code, _, _ = call(server, "GET", "/api/users", token=tokens[role])
        assert code == 403
    users = ok(server, "GET", "/api/users", token=tokens["Admin"])
    assert {u["username"] for u in users} == {"admin1", "poweruser1", "creator1", "reader1"}
    assert all("password" not in str(u) for u in users)


def test_the_last_admin_cannot_be_removed(server, tokens) -> None:
    admin = next(u for u in ok(server, "GET", "/api/users", token=tokens["Admin"]) if u["username"] == "admin1")
    code, _, data = call(server, "PATCH", f"/api/users/{admin['id']}", {"role": "Reader"}, token=tokens["Admin"])
    assert code == 422
    assert data["detail"] == "Keep at least one active Admin"


def test_a_deactivated_user_is_signed_out(server, tokens) -> None:
    ok(server, "POST", "/api/users", {"username": "temp1", "password": PASSWORD, "role": "Creator"},
       token=tokens["Admin"], status=201)
    token = ok(server, "POST", "/api/login", {"username": "temp1", "password": PASSWORD})["token"]
    temp = next(u for u in ok(server, "GET", "/api/users", token=tokens["Admin"]) if u["username"] == "temp1")
    ok(server, "PATCH", f"/api/users/{temp['id']}", {"active": False}, token=tokens["Admin"])
    code, _, _ = call(server, "GET", "/api/profiles", token=token)
    assert code == 401


def test_logout_ends_the_sign_in(server, tokens) -> None:
    token = ok(server, "POST", "/api/login", {"username": "reader1", "password": PASSWORD})["token"]
    code, _, _ = call(server, "POST", "/api/logout", token=token)
    assert code == 204
    code, _, _ = call(server, "GET", "/api/profiles", token=token)
    assert code == 401


def test_back_to_solo_mode_ends_every_sign_in(server, tokens) -> None:
    ok(server, "POST", "/api/mode", {"mode": "solo"}, token=tokens["Admin"])
    assert ok(server, "GET", "/api/session")["role"] == "Admin"
    code, _, _ = call(server, "POST", "/api/login", {"username": "admin1", "password": PASSWORD})
    assert code == 409
