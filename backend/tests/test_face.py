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
    assert [t[2].value for t in people.tiles] == pytest.approx([c["crew_hours"], c["support_hours"]])
    texts = [exports.live.text_of(x) for x in people.lines]
    assert texts[0].startswith(f"Cutting crew: {c['crew_hours']:.2f} h of work for 2 people")
    assert texts[1].startswith(f"Support crew: {c['support_hours']:.2f} h of work for 1 person")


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
