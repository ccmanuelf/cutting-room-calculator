"""The calculator's own face (the owner, Dec 22): the report opens in the order a cutting room plans an order. Does it
fit the shift, the fabric to issue, the markers to request, the people, then the cost; the people section answers
how many hours of work each crew puts into the order."""

from pathlib import Path

import pytest

from app import exports, service
from app.auth import Who
from app.store import Profile, make_sessionmaker, seed_if_empty

ADMIN = Who("solo", "Admin", "solo")
CREATOR = Who("creator", "Creator", "team")
LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 4800, "pieces_per_marker": 60,
        "marker_length_yd": 8.0, "perimeter_in": 72}


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    session = make_sessionmaker(Path(tmp_path_factory.mktemp("face")) / "face.sqlite")()
    seed_if_empty(session)
    session.commit()
    yield session
    session.close()


def view(db, who=ADMIN, **site):
    pid = db.query(Profile).first().id
    return service.preview_view(db, who, {"profile_id": pid, "lines": [dict(LINE)], "one_run": {"site": site}})


def test_the_sections_follow_the_cutting_room_order(db):
    cover, parts, _ = exports.layout(view(db))
    assert [p.key for p in parts] == ["hours", "materials", "layplan", "people", "cost"]
    assert [c.section for c in cover] == ["hours", "materials", "layplan", "people", "cost"]


def test_a_creator_without_costs_gets_the_same_order_without_cost(db):
    _, parts, _ = exports.layout(view(db, CREATOR))
    assert [p.key for p in parts] == ["hours", "materials", "layplan", "people"]


def test_the_people_section_answers_each_crews_work_hours(db):
    v = view(db)
    c = v["output"]["capacity"]
    people = next(p for p in exports.layout(v)[1] if p.key == "people")
    assert people.value.value == c["work_hours"]  # the one figure the page's tile shows too
    assert c["work_hours"] == pytest.approx(c["crew_hours"] + c["support_hours"])
    assert [t[1] for t in people.tiles] == ["Cutting crew", "Support crew"]
    crew, support = (t[2].value for t in people.tiles)
    assert crew == pytest.approx(c["crew_hours"], abs=0.01) and support == pytest.approx(c["support_hours"], abs=0.01)
    assert round(crew + support, 2) == round(c["work_hours"], 2)  # the parts add up to the total as shown
    texts = [exports.live.text_of(x) for x in people.lines]
    assert texts[0].startswith(f"Cutting crew: {crew:.2f} h of work for 2 people")
    assert texts[1].startswith(f"Support crew: {support:.2f} h of work for 1 person")


def test_with_no_support_crew_the_cutting_crew_carries_it_all(db):
    one = next(p for p in exports.layout(view(db))[1] if p.key == "people")
    people = next(p for p in exports.layout(view(db, support_crew=0))[1] if p.key == "people")
    assert people.value.value == pytest.approx(one.value.value)  # the same work, all on one crew
    assert exports.live.text_of(people.lines[1]).startswith("No support crew")


def test_each_section_carries_the_math_behind_its_own_answer(db):
    report = exports.pdf_report(view(db))
    math = {s.key: [f for step in s.math for f in step.formulas] for s in report.sections}
    assert math["people"] and math["hours"]
    people_text = " ".join(str(f) for f in math["people"])
    assert "Cutting crew minutes" in people_text and "Printing" not in people_text


def test_a_run_saved_before_the_people_section_reads_its_work_hours():
    saved = {"markers": [], "minutes": {"crew": 400.0, "marker_making": 0.0},
             "capacity": {"cutting_hours": 4.0, "crew_hours": 6.0, "support_hours": 1.5, "support_crew": 1}}
    assert service.before_the_support_crew(saved)["capacity"]["work_hours"] == 7.5


def test_per_piece_ticketing_names_its_time_where_the_hours_depend_on_it(db):
    pid = db.query(Profile).first().id
    v = service.preview_view(db, ADMIN, {"profile_id": pid, "lines": [dict(LINE)], "choices": {"ticketing": "piece"}})
    parts = {p.key: p for p in exports.layout(v)[1]}
    for key in ("hours", "people"):
        assert "Ticketing per piece" in [c[0] for c in parts[key].conditions], key
    stack = {p.key: p for p in exports.layout(view(db))[1]}
    assert "Ticketing per piece" not in [c[0] for c in stack["people"].conditions]


class _Names:
    """Named cells for the workbook evaluator (tests/xlsx_eval.py)."""

    def __init__(self, **values):
        self.values = values

    def name(self, name):
        return self.values[name]


# (total, cutting crew, support crew) hours: the owner's Mac check (6.99 shown beside 6.49 + 0.49), a gap the other
# way, ties, a support crew of 0, and parts that already add up.
# The page's frontend/tests/unit/shown-parts.test.ts holds the same cases and parts, so both show the same.
CASES = [(6.9861, 6.4936, 0.4925, 6.5, 0.49), (2.012, 1.006, 1.006, 1.0, 1.01), (2.0, 1.005, 0.995, 1.0, 1.0),
         (7.2325, 7.2325, 0.0, 7.23, 0.0), (8.07, 7.23, 0.84, 7.23, 0.84), (0.0149, 0.0074, 0.0075, 0.0, 0.01),
         (10.996, 5.498, 5.498, 5.5, 5.5)]


@pytest.mark.parametrize(("t", "a", "b", "want_a", "want_b"), CASES)
def test_the_shown_crew_hours_add_up_to_the_shown_total_in_the_report_and_the_workbook(t, a, b, want_a, want_b):
    from .xlsx_eval import Parser
    X = exports.live.X
    sa, sb = exports.shown_parts(X(t, "t", 2), X(a, "a", 2), X(b, "b", 2))
    assert (sa.value, sb.value) == (want_a, want_b)
    shown_total = float(exports.mathview.half_up(t, 2))
    assert round(sa.value + sb.value, 2) == shown_total
    assert abs(sa.value - a) <= 0.0100001 and abs(sb.value - b) <= 0.0100001
    names = _Names(t=t, a=a, b=b)
    assert Parser(names, sa.expr).run() == pytest.approx(sa.value)  # the workbook's cell gives the same
    assert Parser(names, sb.expr).run() == pytest.approx(sb.value)
