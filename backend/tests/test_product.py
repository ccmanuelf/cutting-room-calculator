"""What the numbers are for (the owner, Dec 22): the order's optional product or style and description show on the
PDF cover, in each section's footer and heading line, in the CSV and on the XLSX summary and section sheets; left
blank, each says the order names no product. No figure changes with them."""

import csv
import io
import re
from pathlib import Path

import pytest
from fastapi import HTTPException
from openpyxl import load_workbook

from app import exports, service
from app.auth import Who
from app.sample import sample_order
from app.store import Profile, make_sessionmaker, seed_if_empty

from .pdftext import pdf_text

ADMIN = Who("solo", "Admin", "solo")
LINE = {"item": "Tee", "size": "M", "color": "Navy", "fabric_type": "Body", "quantity": 4800, "pieces_per_marker": 60,
        "marker_length_yd": 8.0, "perimeter_in": 72}


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    session = make_sessionmaker(Path(tmp_path_factory.mktemp("product")) / "product.sqlite")()
    seed_if_empty(session)
    session.commit()
    yield session
    session.close()


def view(db, **about):
    pid = db.query(Profile).first().id
    return service.preview_view(db, ADMIN, {"profile_id": pid, "name": "Week 52 cut", "lines": [dict(LINE)], **about})


def pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf))


def test_the_product_reads_on_every_export(db):
    v = view(db, product="  Polo shirt, style P-200 ", description="Navy jersey, short sleeve")
    assert v["inputs"]["product"] == "Polo shirt, style P-200"
    rows = list(csv.reader(io.StringIO(exports.to_csv(v).decode())))
    assert rows[:3] == [["Result", "Week 52 cut"], ["Product or style", "Polo shirt, style P-200"],
                        ["Description", "Navy jersey, short sleeve"]]
    book = load_workbook(io.BytesIO(exports.to_xlsx(v, "es", "us")))
    summary = book.worksheets[0]
    assert summary["A4"].value == "Producto: Polo shirt, style P-200 · Navy jersey, short sleeve"
    assert all("Week 52 cut · Polo shirt, style P-200" in ws["A1"].value for ws in book.worksheets[1:4])
    text = " ".join(pdf_text(exports.to_pdf(v)).split())
    assert "Product: Polo shirt, style P-200 · Navy jersey, short sleeve" in text
    assert "1 · Cutting hours and capacity · Polo shirt, style P-200" in text  # the footer
    assert "Section 1 of 5 · Cutting room calculator · Week 52 cut · Polo shirt, style P-200" in text  # heading line


def test_a_blank_product_says_the_order_names_none(db):
    v = view(db)
    rows = list(csv.reader(io.StringIO(exports.to_csv(v, "es").decode())))
    assert rows[1] == ["Producto o estilo", "no se nombra en la orden"]
    assert "The order names no product" in " ".join(pdf_text(exports.to_pdf(v)).split())
    del v["inputs"]["product"], v["inputs"]["description"]  # a result saved before the fields existed
    assert exports.subject_line(v, "en") == "The order names no product"


def test_a_long_product_keeps_the_cover_on_one_page(db):
    short = exports.to_pdf(view(db, product="Tee"))
    long = exports.to_pdf(view(db, product="P" * 120, description="Description " * 20))
    assert pages(long) == pages(short)


def test_no_figure_changes_with_the_product(db):
    assert view(db, product="Tee", description="Any")["output"] == view(db)["output"]


@pytest.mark.parametrize("about, message", [
    ({"product": "x" * 121}, "Product or style is longer than 120 characters"),
    ({"description": "x" * 241}, "Description is longer than 240 characters"),
    ({"product": "Two\nlines"}, "Product or style is one line of text"),
    ({"product": 5}, "Product or style is one line of text"),
])
def test_a_product_past_its_limits_stops_the_run_with_its_name(db, about, message):
    with pytest.raises(HTTPException) as stopped:
        view(db, **about)
    assert stopped.value.status_code == 422 and stopped.value.detail == message


def test_the_sample_carries_a_made_up_product():
    assert sample_order()["product"]
