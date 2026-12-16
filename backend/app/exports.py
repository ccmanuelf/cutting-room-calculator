"""Exports of a saved result: CSV, XLSX and PDF for people, and the JSON hand-off file (conventions note, section 6).

All four are copies of what result_view returns for the person exporting, so an everyday user's export carries no
rate or cost, in any format. The hand-off file carries none, whoever exports it. Numbers are rounded the way the
page shows them (report_rows), so the exports and the screen agree.
"""

from __future__ import annotations

import csv
import io
import json

from fpdf import FPDF
from openpyxl import Workbook

from . import APP_VERSION

# Display precision, shared with the page (frontend/src/lib/format.ts).
DECIMALS = {"yd": 2, "min": 2, "h": 2, "days": 2, "$": 2, "$/piece": 4, "pieces/week": 0, "plies/week": 0,
            "pieces/h": 0, "plies/h": 1, "share": 2, "count": 0, "people": 0}


def fmt(value: float, unit: str):
    places = DECIMALS.get(unit, 2)
    rounded = round(float(value), places)
    return int(rounded) if places == 0 else rounded


def report_rows(view: dict) -> dict[str, list[list]]:
    """Every table a person sees, as rows of [label, value, unit] (and the cut plan's own columns)."""
    out = view["output"]
    m, c, bom = out["minutes"], out["capacity"], out["bom"]
    summary = [
        ["Order", view["name"], ""], ["Site profile", view["profile"], ""],
        ["Settings version", view["settings_version"], ""], ["Saved", view["created_at"], ""],
        ["Run by", view["created_by"], ""], ["Pieces ordered", out["order"]["quantity"], "pieces"],
        ["Pieces cut", out["order"]["pieces_cut"], "pieces"], ["Pieces over the order", out["order"]["over"], "pieces"],
        ["Spreads", out["counts"]["spreads"], "count"], ["Plies", out["counts"]["plies"], "count"],
    ]
    cut_plan = [["Spread", "Group", "Plies", "Lay length (yd)", "Items (pieces per ply)", "Pieces cut"]]
    for s in out["spreads"]:
        items = "; ".join(f"Row {i['row']} {i['item']} {i['size']}".strip() + f" x {i['pieces_per_ply']}"
                          for i in s["items"])
        cut_plan.append([s["index"], s["group"], s["plies"], fmt(s["lay_length_yd"], "yd"), items, s["pieces"]])
    lines = [["Row", "Item", "Size", "Color", "Fabric type", "Ordered", "Cut", "Over", "Exact"]]
    for ln in out["lines"]:
        lines.append([ln["row"], ln["item"], ln["size"], ln["color"], ln["fabric_type"], ln["quantity"],
                      ln["pieces_cut"], ln["over"], "yes" if ln["exact"] else "no"])
    bom_rows = [
        ["Fabric", fmt(bom["fabric_yd"], "yd"), "yd"], ["Fabric per piece", round(bom["fabric_yd_per_piece"], 4), "yd"],
        ["Marker", fmt(bom["marker_yd"], "yd"), "yd"], ["Marker per piece", round(bom["marker_yd_per_piece"], 4), "yd"],
        ["Rolls", bom["rolls"], "count"],
    ] + [[f"{g['group']}: fabric", fmt(g["fabric_yd"], "yd"), "yd"] for g in bom["groups"]] + [
        [f"{g['group']}: rolls", g["rolls"], "count"] for g in bom["groups"]]
    minutes = [
        ["Spreading", fmt(m["spreading"], "min"), "min"], ["Roll loading", fmt(m["roll_loading"], "min"), "min"],
        ["Cutting", fmt(m["cutting"], "min"), "min"], ["Handling", fmt(m["handling"], "min"), "min"],
        ["Plotter handling", fmt(m["plotter_handling"], "min"), "min"], ["Crew time", fmt(m["crew"], "min"), "min"],
        ["Printing (plotter)", fmt(m["printing"], "min"), "min"],
        ["Marker making", fmt(m["marker_making"], "min"), "min"],
    ]
    capacity = [
        ["Pieces per week", fmt(c["pieces_per_week"], "pieces/week"), "pieces/week"],
        ["Plies per week", fmt(c["plies_per_week"], "plies/week"), "plies/week"],
        ["Pieces per shift hour", fmt(c["pieces_per_hour"], "pieces/h"), "pieces/h"],
        ["Plies per shift hour", fmt(c["plies_per_hour"], "plies/h"), "plies/h"],
        ["Hours per week", c["hours_per_week"], "h"], ["Working days per week", fmt(c["working_days_per_week"], "days"), "days"],
        ["Days of cutting", fmt(c["days"], "days"), "days"], ["Set by", c["bottleneck"], ""],
        ["Crew hours", fmt(c["crew_hours"], "h"), "h"], ["Plotter hours", fmt(c["plotter_hours"], "h"), "h"],
        ["Table hours", fmt(c["table_hours"], "h"), "h"],
        ["Crew needed", c["crew_needed"], "people"], ["Horizon", c["horizon_days"], "days"],
        ["Share of one week", fmt(c["share_of_week"], "share"), "share"],
        ["Share of the horizon", fmt(c["share_of_horizon"], "share"), "share"],
    ]
    tables = {"Summary": summary, "Order lines": lines, "Cut plan": cut_plan, "BOM": bom_rows, "Minutes": minutes,
              "Capacity": capacity}
    if "cost" in out:
        cost = out["cost"]
        labels = {"spreading": "Spreading", "roll_loading": "Roll loading", "cutting": "Cutting",
                  "handling": "Handling", "plotter_handling": "Plotter handling", "marker_making": "Marker making"}
        tables["Cost"] = [[labels[k], fmt(v, "$"), "$"] for k, v in cost["labor_by_activity"].items()] + [
            ["Labor", fmt(cost["labor"], "$"), "$"], ["Marker", fmt(cost["marker"], "$"), "$"],
            ["Total", fmt(cost["total"], "$"), "$"], ["Per piece", fmt(cost["per_piece"], "$/piece"), "$/piece"]]
    assumptions = [["Flag", f, ""] for f in out.get("flags", [])] + [["Warning", w, ""] for w in out["warnings"]]
    assumptions += [["Differs from default", f"{d['label']}: {d['value']} (default {d['default']})", d["unit"]]
                    for d in view["differs_from_default"]]
    assumptions += [["One-run change", f"{d['label']}: {d['from']} -> {d['to']}", d["unit"]]
                    for d in view["one_run_changes"]]
    tables["Assumptions"] = assumptions or [["None", "", ""]]
    return tables


_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _cell(value):
    """Text that a spreadsheet would read as a formula (an item named "=..." for example) is kept as text."""
    if isinstance(value, str) and value.startswith(_FORMULA_START):
        return "'" + value
    return value


def _safe_rows(rows: list[list]) -> list[list]:
    return [[_cell(v) for v in row] for row in rows]


def to_csv(view: dict) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    for name, rows in report_rows(view).items():
        writer.writerow([_cell(name)])
        writer.writerows(_safe_rows(rows))
        writer.writerow([])
    return buf.getvalue().encode("utf-8")


def to_xlsx(view: dict) -> bytes:
    book = Workbook()
    book.remove(book.active)
    for name, rows in report_rows(view).items():
        sheet = book.create_sheet(name[:31])
        for row in _safe_rows(rows):
            sheet.append(row)
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def _latin(text) -> str:
    return str(text).replace("·", "-").replace("→", "->").encode("latin-1", "replace").decode("latin-1")


def to_pdf(view: dict) -> bytes:
    pdf = FPDF(orientation="L")
    pdf.set_auto_page_break(True, 12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, _latin(f"Cutting room plan: {view['name']}"), new_x="LMARGIN", new_y="NEXT")
    for name, rows in report_rows(view).items():
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, _latin(name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        with pdf.table(text_align="LEFT", first_row_as_headings=name in ("Cut plan", "Order lines")) as table:
            for row in rows:
                table.row([_latin(v) for v in row])
        pdf.ln(2)
    return bytes(pdf.output())


def to_handoff(view: dict) -> bytes:
    """The JSON hand-off file: minutes and quantities only, never rates or cost, whoever exports it."""
    out = view["output"]
    m, counts, bom = out["minutes"], out["counts"], out["bom"]
    flags_text = " ".join(out.get("flags", []))

    def line(step, resource, driver, count, minutes, source):
        return {"area": "Cutting", "step": step, "resource": resource, "driver": driver, "count": count,
                "minutes_per_unit": minutes / count if count else 0.0, "minutes": minutes, "source": source}

    spread_src = "estimated" if "Spreading" in flags_text else "default"
    work = [
        line("Print marker", "Plotter", "marker yards", bom["marker_yd"], m["printing"], "default"),
        line("Plotter handling", "Support crew", "marker jobs", counts["marker_jobs"], m["plotter_handling"],
             "estimated" if "Plotter handling" in flags_text else "default"),
        line("Spread", "Crew", "plies", counts["plies"], m["spreading"], spread_src),
        line("Load rolls", "Crew", "rolls", bom["rolls"], m["roll_loading"], "default"),
        line("Cut", "Crew", "spreads", counts["spreads"], m["cutting"], "default"),
        line("Handle stacks", "Crew", "stacks", counts["stacks"], m["handling"],
             "estimated" if "Ticketing per piece" in flags_text else "default"),
    ]
    if out["capacity"]["marker_making_on"]:
        work.append(line("Make marker", "Marker maker", "new markers", counts["new_markers"], m["marker_making"],
                         "estimated"))
    material = [{"item": f"Fabric {g['group']}", "unit": "yd", "quantity": g["fabric_yd"], "waste_percent": 0,
                 "source": "derived"} for g in bom["groups"]]
    material.append({"item": "Marker paper", "unit": "yd", "quantity": bom["marker_yd"], "waste_percent": 0,
                     "source": "derived"})
    data = {
        "format_version": 1,
        "conventions_version": "1.1",
        "calculator": "cutting-room",
        "app_version": APP_VERSION,
        "purpose": "crp",
        "created_at": view["created_at"],
        "settings_version": view["settings_version"],
        "order": {"name": view["name"], "quantity": out["order"]["quantity"], "unit": "pieces"},
        "work_lines": work,
        "material_lines": material,
        "flags": list(out.get("flags", [])) + list(out["warnings"]),
    }
    return (json.dumps(data, indent=2) + "\n").encode("utf-8")


EXPORTS = {
    "csv": ("text/csv", to_csv),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", to_xlsx),
    "pdf": ("application/pdf", to_pdf),
    "json": ("application/json", to_handoff),
}
