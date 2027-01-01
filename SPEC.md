# SPEC — Cutting room calculator

**Status:** approved (2026-12-16: the owner settled the last open questions that day and approved the build). This
file is the public copy of the approved spec, revision 31, in the app template's format. The calculation sections
below are word for word, except that mentions of the owner's private source documents were reworded for the public
repo (decided by Manuel, 2026-12-17); every value and formula is unchanged.

Provenance: 【M】 the owner said it · 【C】 an agent's inference, removable while a draft. In the word-for-word sections,
the owner's decisions are marked "decided by Manuel" or "Manuel, date" in place of 【M】.

Follows Calculator conventions note v1.4 (`docs/CONVENTIONS.md`, the public copy). The settled decisions are in
`docs/SETTLED.md`; where a line below and a settled decision differ, the settled decision is the later word.

**Dec 19 update (approved by the owner that day, "Approved, start both"):** the approved page look with the math view,
ratio markers step 1 (mixed markers, a marker request list, keep a style family together, maximum plies per fabric
(one value for every fabric since Dec 23, AC32),
an optional splice allowance), the PowerUser guide with tested worked examples, the report layout, a planning horizon
of 1 to 5 shifts, and the Dec 17 review's fixes. Ratio markers step 2 (a joint solver that picks size ratios) was not
part of it; it came on Dec 25 (below).

**Dec 22 update (approved by the owner that day, with roll loading kept on the cutting crew):** a support crew apart
from the cutting crew, from the owner's Dec 20 test of the calculator. The cutting crew spreads, loads rolls and
cuts; the support crew bundles, numbers, racks and tickets the stacks, handles the plotter and makes new markers.
Cutting hours come from whichever runs out first: the cutting crew, the support crew, the plotters or the tables. A
support crew of 0 puts all the work on the cutting crew, as before. Minutes and cost do not change; the worked
example's cutting hours do (AC1, AC23, AC24; `docs/SETTLED.md` 46).

**Dec 22, the calculator's own face (approved by the owner that day):** the app carries its own mark, one of a family of
four, one per calculator, each in its own color: scissors over a ruler on a teal tile (`frontend/public/logo.svg`,
AC25). It shows beside the app's name in the app bar, above the sign-in fields and as the browser tab's icon. The
app's name always shows beside or near it, so screen readers skip the mark. The order takes an optional product or
style and description, named on the answer and every export (AC26); the hand-off file is left as it is, since its
fields are versioned with the other calculators (`docs/CONVENTIONS.md`). The answer follows the order a cutting room
plans in: does the order fit the shift, the fabric to issue, the markers to request, the people, then the cost
(AC28). The tiles, the page's sections, the PDF's sections and the XLSX's section sheets keep that order; a new
section on the people answers the hours of work each crew puts into the order, with each crew's own tile. Every
Spanish screen and report reads in Spanish (AC27, closing D4).

**Dec 23, the simple first screen (approved by the owner that day):** on the approved mock, "Looks perfect!!!"; on
its opening question, inputs and answer, "Yes, go with these."; on who meets it first, "Yes, for every role"; and,
earlier that day, "If it is worth doing, let's do it right." The app opens on one floor question, "How long will this
order take to cut?" ("¿Cuánto se tarda en cortar esta orden?"), for every role and the demo, as its own tab, Quick
answer (Respuesta rápida); the full planner, Plan an order, is unchanged and one tap away (S8, AC31). Its few inputs
are what is being cut, the pieces for each fabric color (a color can be split by size, and the sizes add up into the
order's one marker, the owner's "Add them up") and when the order is due, as quick buttons from today to in 5 days,
one cutting shift a day (the owner's "Quick buttons"), which set the planning horizon of 1 to 5 shifts. The app lists
no styles: it is generic, for whatever silhouettes the person plans to cut (the owner, Dec 23: "there should not been
styles listed. The app is generic and adaptable to whatever the user is planning to cut"). In their place, a short
"What you're cutting" line ("Lo que va a cortar") holds only what the marker math needs, the marker length and the
garments per marker, filled in from the sample's marker (8.749 yd, 8) and editable right there (the owner, Dec 23:
"Yes, do that"); both go on every color's line. The rest of that line (perimeter per piece, drill holes, panels)
comes from the sample's line, an order of one's own sends the generic item word "Garment" ("Prenda") and no
product, and every other value comes from the site's settings, the same ones the full planner uses. The screen sends
the full planner's own request for the same order to the same live answer, so no figure is worked out apart from it
and no figure changes.

**Dec 23, one set of cutting values (the owner's word that day):** on the fabric list the settings carried, "Fabric
list? Are your serious?", and to the plan to take it out, "Yes, send the fix". The calculator is open and generic,
for any shop (apparel, upholstery, automotive seating), so it carries no list of fabrics. Settings hold one set of
cutting values for every fabric: maximum plies, roll length, cuttable width, end allowance, relaxation time, splice
allowance and the overproduction tolerance, with the values they shipped with (32 plies, 150 yd, 60 in, 1 in at each
end, relaxation and splice allowance off, 3%). A fabric is a name typed on the order, on the quick screen's sample
line and in the full planner: a label on the order and on every export, which selects no value. Asked whether two
typed fabric names should stay apart, in separate spreads and roll counts, he answered "Keep them apart": the name
groups the order's lines, so two names never share a spread and each gets its own rolls (`docs/SETTLED.md` 17, 20).
A store saved with a fabric list folds once into one set, and every result saved before keeps what it used (AC32).

**Dec 23, the quick screen's inputs (the owner's word that day):** on the inputs a line leader is asked for,
"Perimeter per piece? No way. Nobody at the shop floor level has this information. Fabric type, yes but never as a
list. Again, this is open and generic." The quick screen asks only what the floor reads from the order: the pieces
per color (a total or by size), the marker length, the garments per marker, the due date and the fabric's name,
typed. The "What you're cutting" line gains a Fabric field ("Tela"), a plain text field with no list or suggestions;
the perimeter per piece, drill holes and panels stay the sample line's, as defaults. The name goes on every color's
line, into the full planner's fabric field when Open the full planner opens the order, and on every export; it is a
label and never changes a figure (AC32). While the sample is untouched the field shows the sample's word, Body
(Cuerpo), and the request carries Body; editing it makes the order one's own; Bring the sample back restores it. A
blank name gets the planner's own check and word (AC31).

**Dec 25, ratio markers step 2 (the owner's decisions of Dec 19, and on Dec 25 his start of the build and "Quick plan
on demo"):** in estimate mode, after the quick plan, a joint ply-height search plans the ply heights of every line of a
fabric and color group together, so lines whose quantities never land on the same ply height can still share a spread
(S6d, AC37). His Dec 19 decisions hold: ply heights come from the calculation, with the site's maximum plies the only
cap and the preferred lowest ply height a preference; keep a style family together stays a preference, on by default;
the search waits up to 30 s, with the quick plan shown at once and replaced when the search is done. The search's plan
takes the quick plan's place only when it ranks better on the plan's own first three keys (fewer spreads, then fewer
pieces over, then fewer spreads under the preferred floor), so no figure moves unless the ply heights do. It runs
HiGHS (MIT licence) on the machine, single-threaded and bounded by node counts, so on the same machine the same order
gives the same plan whenever it finishes inside the 30 s cap; the cap is one for the whole order, a search a newer edit
replaced stops at once, and a search that cannot finish leaves the quick plan with a line saying so. Known markers, the sample and the quick screen are not searched. The public demo shows the quick plan only
and says that the search runs on your own computer (the owner, Dec 25: "Quick plan on demo").

## Problem

【M】 A production sequence usually treats cutting as one line with one time. In practice cutting is five activities
(marker printing, roll loading, spreading, cutting, handling) on shared tables and crews, so its capacity is often
overlooked until it becomes the bottleneck. The lay plan logic and the time and cost sheet live apart today. This
calculator joins them: it turns an order into a lay plan (spreads, plies, yards) and then into minutes, cost per piece
and cutting room capacity.

【M】 It serves two purposes, and every result says which numbers belong to which:

- **BOM usage:** fabric yards per piece, marker yards per piece and rolls per order.
- **Capacity planning (CRP):** the hours each activity needs, set against the hours, people, plotters and tables
  available, stated as pieces and plies per week and per hour.

## Who it is for (enterprise)

Cutting rooms in apparel and sewn-products plants, in two tiers (【M】 2026-12-14 and 2026-12-15):

| Tier | Account roles | Typical positions | What they do |
|---|---|---|---|
| Everyday user | Creator, Reader | engineers, supervisors, leaders, shop floor staff | enter order lines, pick a site profile, run the plan, read yards, time, days and the spread-by-spread plan; the calculator uses the rates as hidden defaults |
| Configurator | PowerUser, Admin | higher-level planning, engineering or finance staff | set site profiles, rates, time standards, the cutting values and defaults; the only roles that see or change rates and cost |

Reader views saved results; Creator also enters orders and runs plans; PowerUser also changes settings, rates and
costs; Admin also manages accounts. Solo mode has no sign-in and the one person is Admin; team mode signs everyone in.

## Scenarios

### S1 — Plan an order with known markers
Given a site profile and order lines with pieces per marker and marker length, when a Creator runs the plan, then the
answer shows cutting hours first and shifts second, with the resource that sets them, as the person types; then the
cut plan by fabric and color with its marker list, fabric yards and rolls, minutes by activity, capacity in pieces and
plies per week and per hour, and, past the planning horizon (1 to 5 shifts), how much longer the order takes with the
same crew. The crew is fixed; the page never suggests a different crew size. A saved result keeps the settings version
it used.

### S2 — Quote an order with no marker yet (estimate mode)
Given order lines with yards per piece and no marker, when a Creator runs the plan, then the app searches bites and
plies, cuts every line exactly when overproduction is off (or says no exact plan fits), and never exceeds the table
length or the maximum plies.

### S3 — A configurator changes a setting
Given a PowerUser, when they change a time standard, rate or cutting value and save, then a new settings version is
recorded with who and when, results saved before keep their version, and the next run uses the new one.

### S4 — A configurator tries a value for one run
Given a PowerUser or Admin, when they change a setting for one run, then the result marks the change and
the saved settings stay as they are.

### S5 — Everyday users never see rates or cost
Given a Creator or Reader, when they view settings, results or any export, then no rate or cost appears, and they
cannot change any setting, not even for one run; only the run choices.

### S6 — Export and hand off
Given a saved result, when anyone exports it, then CSV, XLSX and PDF carry the same numbers as the screen (cost only for
configurators), and the JSON hand-off file carries minutes and quantities only, never a rate or cost.

### S6b — Sizes on one marker (ratio markers, step 1)
Given lines of one fabric and color that name the same shared marker, one of them giving its length, when a Creator
runs the plan, then they are cut from one marker whose repeats are the largest any of its lines needs, the other
lines come out with some pieces over, and the marker list shows that marker once with its sizes, sets, copies, color
and plies.

### S6c — Read the math
Given any answer, when anyone opens See the math, then every number on the page is shown as a named formula with
parentheses around every group and a line with this order's numbers in it, and each line lands on the number shown.

### S6d — Ply heights across sizes (ratio markers, step 2)
Given estimate lines of one fabric and color whose quantities land on different ply heights, when anyone plans them,
then the page shows the quick plan at once and, within 30 s, the plan with the ply heights of all the lines planned
together, with a line saying how many spreads it saved; a saved run is always the searched plan, and on the public demo
the quick plan stays, with a line saying the search runs on your own computer.

### S8 — The quick answer (Dec 23)
Given a supervisor or line leader who knows the order's marker, colors, pieces and due date, when they open the app,
then the simple screen asks "How long will this order take to cut?", takes what is being cut (the marker length, in
yd or in m under the metric switch, the garments per marker, filled in from the sample's marker, and the fabric's
name, typed, filled in with the sample's), the pieces for
each fabric color (a total, or split by size) and the due date (Today, Tomorrow, In 3, 4 or 5 days, one cutting shift a day), and answers in cutting hours
first and shifts second, with the spreads and plies, the fabric to pull and its rolls, and the pieces to cut (and how
many more or fewer than ordered), then says plainly whether it fits before it is due or how many more shifts with the
same crew, and how many more hours, it needs, or to ask for a later date. A line not complete yet makes the answer say
"at least"; a marker length, garments per marker or fabric name the full planner's own field checks would turn down
(blank, 0, negative, not a number, or garments per marker that are not whole; a blank fabric name) leaves the answer out and names the problem in the
planner's words. A line on the answer card names the cut perimeter, panels and drill holes per garment the answer used, read from its
request, and says while they are the sample's (Jan 1 2027, the owner's pick "Show and edit" after the Jan 1 audit found
every order costed with the sample's 120 in unannounced); Change opens the three fields on the card, filled with the
sample's (the perimeter in inches, or centimeters under the metric switch), they go on every color's line as the planner's perimeter
per piece, panels and drill holes, a value the planner's own field checks would turn down says why beside its field,
keeps the fields open and leaves the answer out, editing one makes the order one's own, and Bring the sample back restores
them. See how it's figured lists the marker line and the settings the run used and the backend's own steps with this order's numbers,
and ends with Open the full planner, which opens the same order in Plan an order. A new visitor meets the sample order
with its note; a returning visitor meets the last order they left on this browser (docs/SETTLED.md 41), its marker
length in the units now chosen; a Reader sees the reader note the full planner shows; a server that cannot be reached
shows the app's own load message.

### S7 — Errors
- A missing required input stops the run with a message that names it; it is never read as 0.
- A piece longer than the table is named, and the run stops.
- Hours per week above the legal maximum for the plan year is refused.
- A planning horizon outside 1 to 5 whole shifts is refused (the Dec 17 review found 0 was accepted).
- A wrong password is refused; a deactivated person is signed out; the last Admin cannot be removed.
- Five wrong passwords for one user name in 15 minutes make that name wait the rest of the 15 minutes.
- A value that is not a number, or text over 120 characters, is named by row and field; it never stops the server.
- A shared marker's name is at most 40 characters, so it fits the marker list (added with ratio markers, Dec 19).
- One run has limits so it can't hold the machine for long: at most 200 order lines, 1,000,000 pieces a line, 20,000
  spreads, and a bounded number of lay shapes to search. Past one, the run stops with a message to split the order. On
  a very large shareable group the search stops at its work limit and the result says so (the plan still cuts the order).
  These are limits added by the security audit, not values from the approved spec.
- Added by the security audit before the public demo (Dec 25, the owner: "Audit first"), in every mode: a request body
  over 512 KB is refused (413), counted as it arrives when it has no length; 512 KB holds the largest order the limits
  above allow, every text at its limit in accented Spanish. An order line holds plain values only: text for its names,
  a number (or a number as short text) for its figures and true or false for New marker and grouping; anything else is
  refused (422), and a shared marker is kept trimmed. A saved order name is cut to 120 characters, as its result's. The
  saved list reads only the columns it shows; on the public demo it shows the visitor's newest 50 (AC36), and without
  the demo every saved result. Workbook text that starts like a
  formula stays text in every cell, the XLSX tile of fabric type and color included.

## Expectations

From the approved spec's *Limits* (【M】): the calculator gives realistic estimates from configurable rates. It does
not make markers (it counts the time to nest a new marker when that option is on), treat relaxation as labor (relaxation
hours count against table hours), queue the plotter, handle shade or defects (end allowance, and since Dec 19 an optional splice allowance per fabric,
are the waste levers), schedule the shop floor, or serve as the costing system of record. It holds no company names, real rates or real
orders: sites and items are generic, sample orders are made up, and rates are flat round placeholders ($12 an hour,
$1.00 a yard) that a configurator replaces.

## Goals

- 【M】 "Not intended to be perfect, exact neither the whole truth but a very good approach for realistic estimates as
  long as these are flexible to be configurable, starting by good default values."
- 【M】 Cutting shown as the activities it is, each with its own resource, so the bottleneck (crew, plotters or tables)
  is visible.
- 【M】 Every number traceable: the settings version, each value that differs from the default and each one-run change
  are listed on the result.

## Approaches considered

1. **One local calculator: lay plan and time sheet joined, with saved results (chosen).** Right when the lay plan
   drives the minutes and the people who own the rates are not the people who run plans. It needs a backend and
   storage, which the conventions note's Local kind gives.
2. **Two tools, as today: a lay plan sheet and a time and cost sheet.** Right when one person does both and no one else
   runs plans. Its cost is the re-keying between them, and capacity hidden in one line of the sequence.
3. **A page with no backend, everything in the browser.** Right for a single person's quick estimate with nothing to
   keep. It cannot hold versioned settings, saved results or roles, which the conventions note requires.

## Acceptance criteria

| ID | Criterion (observable) | Verified by |
|---|---|---|
| AC1 | The worked example's made-up order gives 644.44 yd, 5 rolls, 483.94 crew min (433.95 for the cutting crew of 2, 49.99 for the support crew of 1), 4.52 cutting hours (0.565 of an 8-hour shift), 48,846 pieces or 814 plies per week at 46 h (42,475 or 708 at 40 h), $112.79 and $0.0235 a piece | `backend/tests/test_engine_worked_example.py`, `test_api.py::test_the_worked_example_through_the_app`, `test_guide.py`, `frontend/tests/e2e/calculator.spec.ts` |
| AC2 | The private check, on a real order kept outside the repo, at a 40 h week as a one-run setting with end allowance and plotter handling at 0, matches every time and cost line to the cent | `scripts/private_check.py`, run against the private folder (never committed) |
| AC3 | With overproduction off, every line's pieces cut equal its quantity, or the result says no exact plan fits | `test_engine_layplan.py::test_every_line_cuts_exactly_without_overproduction` |
| AC4 | No spread holds two colors or two fabrics; a line that does not allow grouping gets its own spreads | `test_no_spread_mixes_colors_or_fabric_types`, `test_a_line_that_does_not_allow_grouping_gets_its_own_spreads` |
| AC5 | No spread is above the maximum plies or longer than the table | `test_engine_layplan.py` (every test asserts the plan), `test_a_piece_longer_than_the_table_is_named` |
| AC6 | Everyday users see no rate or cost on screen or in any export, and cannot save or change settings, even for one run | `test_api_team.py::test_everyday_roles_see_no_rate_or_cost_setting`, `::test_everyday_roles_cannot_save_settings`, `::test_a_creator_runs_with_run_choices_only`, `::test_an_everyday_export_carries_no_rate_or_cost`, `::test_an_everyday_pdf_has_no_cost_table` |
| AC7 | A saved settings change makes a new version with who and when; old results keep theirs | `test_api.py::test_a_settings_change_makes_a_new_version_and_old_results_keep_theirs` |
| AC8 | A one-run change is marked in its result and saves nothing | `test_api.py::test_a_one_run_change_is_marked_in_the_result_and_saves_nothing` |
| AC9 | Every run is saved; a rerun adds a new result; no route changes or deletes one | `test_a_saved_result_is_kept_and_a_rerun_adds_a_new_one`, `test_a_saved_result_has_no_route_to_change_or_delete_it` |
| AC10 | CSV, XLSX and PDF carry the screen's numbers; the hand-off file follows the conventions note and carries no rate or cost, whoever exports it | `test_api.py` export tests, `test_the_hand_off_file_follows_the_conventions_note_and_carries_no_cost`, `test_the_hand_off_file_carries_the_capacity_answer_the_result_shows` |
| AC11 | Hours per week defaults to the legal maximum for the plan year and cannot be set above it | `test_hours_per_week_cannot_pass_the_legal_maximum_for_the_plan_year` |
| AC12 | Solo mode runs without sign-in as Admin; team mode signs everyone in with the four roles | `test_solo_mode_needs_no_sign_in_and_is_admin`, `test_team_mode_asks_everyone_to_sign_in`, `test_only_an_admin_manages_accounts` |
| AC13 | The page calls exactly the routes the backend has, and the backend has no route the page does not call | `test_app.py::test_the_app_has_exactly_the_routes_the_page_calls`, `frontend/tests/unit/api.test.ts` |
| AC14 | The last inputs used are kept per person for the next run | `test_api_team.py::test_last_inputs_are_kept_per_person` |
| AC16 | Lines that share a marker are cut from one marker: its repeats are the largest its lines need, one line gives the length, markers are shared only inside one fabric and color, and the marker list shows it once | `test_engine_markers.py` |
| AC17 | The splice allowance is off by default; when on, each roll joint adds one marker's sets | `test_engine_markers.py::test_the_splice_allowance_is_off_by_default`, `::test_the_splice_allowance_adds_one_marker_of_sets_at_each_roll_join` |
| AC18 | Every formula in the math view lands on the number the page shows, in English and Spanish, yards and meters: each carries the calculation's own figure, whole, and rounds only where it is shown | `test_mathview.py` |
| AC19 | Every worked example in the User Guide gives the guide's numbers through the app, in both languages, and an altered example fails | `test_guide.py` |
| AC20 | Run again repeats a run's one-run changes; the horizon takes only 1 to 5 whole shifts; the settings a run used show exactly, never rounded | `test_api.py::test_run_again_keeps_the_one_run_changes`, `::test_the_planning_horizon_takes_only_1_to_5_whole_shifts`, `::test_the_settings_a_run_used_are_exact_not_rounded`, `frontend/tests/unit/units-format.test.ts` |
| AC21 | The PDF report opens with a cover of one-line answers linked to stand-alone sections (hours and capacity, marker list and lay plan, materials, and cost for PowerUser and Admin) and ends with an appendix of full tables; the XLSX has the same structure with live formulas: every figure in it, the sentences and full tables included, is a formula on its Inputs sheet, so a changed input moves every sheet to what a run with that input shows; only the flags and warnings stay as the run found them | `test_api.py::test_pdf_export_is_the_report`, `::test_xlsx_export_has_the_report_sheets_and_live_math`, `test_report_kit.py`, `test_xlsx_live.py` |
| AC22 | The minutes by activity (their two totals stay in view), the math and the settings this run used start folded, each behind its own button that opens and closes by mouse or keyboard, reports its state (`aria-expanded`) and names its section; the answer, the tiles, the flow, the lay plan and the marker list stay in view; See the math and the flow's links open what they point to; no number and no export changes; warnings and flags the reader needs stay in view, so the settings' heading counts the values that are estimates, and the settings open by themselves when a setting was changed for this run only, so S4 and AC8's mark shows (【M】 Dec 21). 【C】 A fold lasts while a complete result is shown: an edit that leaves no complete answer folds it again; each saved result opens folded | `frontend/tests/unit/folds.test.ts`, e2e `calculator.spec.ts` |
| AC23 | The cutting crew carries spreading, roll loading and cutting; the support crew carries handling, plotter handling and marker making; cutting hours are set by whichever of the cutting crew, the support crew, the plotters or the tables runs out first, the page, the math and the PDF and XLSX name the one that sets the pace, and the CSV and the hand-off name the two crews; a support crew of 0 gives the worked example's earlier answer, 5.04 h and 43,800 pieces a week | `test_engine_worked_example.py::test_no_support_crew_puts_all_the_work_on_the_cutting_crew`, `::test_the_support_crew_can_set_the_pace`, `test_mathview.py`, `test_xlsx_live.py`, `frontend/tests/unit/plan-answer.test.ts` |
| AC24 | Settings saved before the support crew get it at its default of 1 person, and the crew reads as the cutting crew; a result saved before it reads it as 0, so its math, its settings used and every export give the numbers it was saved with | `test_api.py::test_a_store_saved_before_the_support_crew_gets_it_and_its_old_results_keep_theirs` |
| AC25 | 【M】 (Dec 22) The app shows its own mark, scissors over a ruler on a teal tile (`frontend/public/logo.svg`, with PNG copies for browsers and home screens that take no SVG icon): beside the app's name in the app bar, above the sign-in fields and as the browser tab's icon, served by the backend; no number and no export changes | e2e `shell.spec.ts` |
| AC26 | 【M】 (Dec 22) The answer, the PDF's cover, the CSV and the XLSX summary name the product the numbers are for (the optional product or style and description, trimmed, or a line saying the order names none); a named product also follows the result's name on each PDF section's heading line, cut to the line, and the section's name in its footer, cut to its half of the footer, and atop each XLSX section sheet; a product past its length or on two lines stops the run with its name; a long one keeps the cover on its one page; the sample carries a made-up product; no number and no hand-off field changes | `backend/tests/test_product.py`, `frontend/tests/unit/plan-answer.test.ts`, e2e `calculator.spec.ts` |
| AC27 | 【M】 (Dec 22, closing D4) On the Spanish page and in the Spanish PDF, CSV and XLSX, every setting's label, note and unit word, every message the backend writes (errors, flags, warnings, settings version notes) and every one-run change reads in Spanish; English is unchanged; a name the person typed (a fabric, a site profile, the order's own text) stays as typed. The page holds the setting words in its locale files and the backend holds the same Spanish for the reports, kept equal by a test | `backend/tests/test_words.py`, `frontend/tests/unit/setting-words.test.ts`, e2e `shell.spec.ts` |
| AC28 | 【M】 (Dec 22) The tiles, the page's sections, the PDF's cover and sections and the XLSX's section sheets follow the cutting room's order: does it fit the shift (shifts, capacity), the fabric to issue, the markers to request, the people, then the cost for PowerUser and Admin; the rolls show inside the fabric tile rather than in a tile of their own. The people section and its tile answer the crews' hours of work for the order, one figure from the engine (`capacity.work_hours` = ((cutting crew minutes) + (support crew minutes)) ÷ (60), 8.07 h in the worked example), with one tile a crew; the two crews' hours, wherever they show beside that total, are shown so they add up to it as shown (each rounded to the hundredth, the one whose rounding moved it furthest the other way taking a missing hundredth: 7.23 + 0.84 in the worked example; the owner's Mac check, Dec 22), with the minutes by activity and the math behind those minutes; with no support crew it says the cutting crew carries all of it, for the same hours | `backend/tests/test_face.py`, `backend/tests/test_api.py`, `backend/tests/test_xlsx_live.py`, `frontend/tests/unit/shown-parts.test.ts`, e2e `calculator.spec.ts` |
| AC29 | 【M】 (Dec 23, the owner's yes to fix the Dec 22 older-data and translation review) A store or a saved result an older version wrote opens through the real server: a settings version takes today's labels, notes, units and marks and gets a missing setting from the seed with no stored value changed (a missing splice allowance reads off, the value the engine used, marked "before this setting" on a saved run), and no fabric type, profile or site is added or removed; a saved result missing any part its views and exports read opens as an earlier version's result with its numbers as saved, never recomputed. New runs keep their flags and warnings, and new settings versions their notes, as codes with their values, written in the reader's language when read; older English that reads as a shipped wording is read as its code, and a blank order name is kept blank and named "Untitled order" / "Orden sin nombre". On the Spanish page and in the Spanish reports the seed's own names (Site A and B, Body, Main, Lining, Vinyl or upholstery) read in Spanish while the store keeps them, and stay in English wherever a person gave another of the same list that Spanish name; the sample's own words (item, color, name, product, description) read in Spanish on a run of the sample, while the request and the store keep the English; names a person typed stay as typed. Every number the backend shows rounds half up (22.985 is 22.99), a figure shown to fixed places with its trailing zeros, and the math's cutting hours step ends on the hours as the answer shows them; the crews' hours add up to the work hours in the meters, the hours chart and the capacity table too. The full tables (PDF, XLSX, CSV) and the guide follow AC28's order, settings and notes last. A guide example opened on settings that are not the guide's says so on the plan screen. After the owner's Mac sweep (Dec 23, his yes to fix every finding): the labor and the marker paper add up to the order's cost as shown on the cost tile and the cost line, by the same rule as the crews' hours, and the minutes table's labor total reads the cost line's labor (the cost table and its chart keep each row rounded alone); every copy of the crews' hours on the page, the answer's line included, reads the same parts; the page shows the marker list before its lay plan, as the exports and the guide do; a saved run of the sample is listed under its own name in the page's language; an order an earlier version saved as "Untitled order" opens with a blank name. No figure changes | `backend/tests/test_old_store.py`, `backend/tests/test_shown_numbers.py`, `backend/tests/guardians/test_shown_numbers_round_half_up.py`, `backend/tests/test_words.py`, `backend/tests/test_names_taken.py`, `backend/tests/test_api.py`, `frontend/tests/unit/names.test.ts`, `frontend/tests/unit/sample-words.test.ts`, `frontend/tests/unit/saved-result.test.ts`, `frontend/tests/unit/guide-differs.test.ts`, `frontend/tests/unit/plan-answer.test.ts`, `frontend/tests/unit/shown-parts.test.ts`, `frontend/tests/unit/plan-name.test.ts`, `frontend/tests/unit/result-order.test.ts`, e2e `calculator.spec.ts`, `shell.spec.ts` |
| AC30 | 【M】 (Dec 23, the owner's Mac recheck and his footer feedback) An order saved with a blank name, the sample included and also one an earlier version stored as "Untitled order", reads "Orden sin nombre" on the Spanish page, saved list, PDF, XLSX, CSV and download names, and "Untitled order" in English; a year shows with no thousands separator (2027) on the page and in every export; the Spanish page, guide and messages name the roles Lector, Creador, Usuario avanzado and Administrador; the report section that shows the marker list before its lay plan is titled "Marker list and lay plan" ("Lista de trazos y plan de tendidos"); the page's footer reads "Made by Manuel Campos for the manufacturing industry" ("Hecho por Manuel Campos para la industria manufacturera") and the PDF's page footer carries the same line beside the page number, the font and icon licences living in the README's credits. No figure changes | `backend/tests/test_api.py` (blank sample name, plan year in every export, the PDF's title and footer, the footer's fit), `backend/tests/test_words.py` (roles in Spanish), `backend/tests/test_xlsx_live.py`, `frontend/tests/unit/year-shown.test.ts`, `frontend/tests/unit/locales.test.ts` |
| AC31 | 【M】 (Dec 23, the simple first screen) The app opens on the simple screen for every role, the demo included; a new visitor meets the sample with its note, Start my own order and Bring the sample back (which also restores the sample's marker, 8.749 yd and 8 garments); a Reader sees the full planner's reader note. No styles are listed: the "What you're cutting" line takes the marker length, garments per marker and the fabric's name (a typed text field with no list, showing the sample's Body, Cuerpo in Spanish, while untouched), and editing any of them makes the order one's own, as any other edit does; Bring the sample back restores all three. Its request for an order is the full planner's request for the same order (the same body to the same live answer): equal on 600 generated orders, small, large and incomplete, with the marker length and garments per marker varied (blank, 0, negative, unreadable and not-whole values included) and typed in yards or in meters, and the fabric name varied (accents, spaces at either end, a long name, blank and spaces only), in both languages and for every role, and the lines it leaves out ("at least") are the lines the planner leaves out; a marker or a fabric name the planner's checks turn down leaves the answer out on both, and every color line carries the typed name, trimmed as the planner's field sends it. The simple answer equals the planner's for the same order (the sample, one color due tomorrow, a large two-color order split by size, an incomplete one, and a typed marker in yards and in meters), every figure on it is read from the response and shown with the page's rounding, and no figure changes. Open the full planner opens the same order in Plan an order, the typed fabric name in each line's fabric field, with the same hours as the same order named Body (the name changes no figure), and the planner's side of that check is the form it opens with, untouched: a marker typed with more than 6 decimals is read as the planner's field holds it, rounded to 6 decimals in the page's units, on both (the separate review, Dec 23). A returning visit shows the last order this person left on this browser (Where data goes), and a first visit the sample; a server that cannot be reached shows the app's load message. Each line's message is tied to its field (`aria-describedby`, `aria-invalid`), and each line's fields name the line ("Color, line 2"). It reads in English and Spanish, and at 360 px nothing is cut off, no tap target is under 44 px and no text under 14 px. The guide's quick example, which types a fabric name other than the sample's, gives the guide's figures through the app, in both languages, the same as with the sample's name, and an altered example fails. (Jan 1 2027) The cut details the card shows and takes (perimeter, panels, drill holes) go into that same request, equal to the planner's on the same 600 generated orders with the details varied (the sample's, typed, in inches or centimeters, and values the planner turns down); untouched, they are the sample's, so no figure changes; on the screen the guide's quick order at 240 in of perimeter gives 3.3 h (2.1 h at the sample's 120 in), the planner opens with the typed details, a perimeter of 0 leaves the answer out with "Must be more than 0" tied to its field, the metric switch converts it, a returning visit keeps it and Bring the sample back restores the sample's | `frontend/tests/unit/simple-body.test.ts`, `frontend/tests/unit/simple-kept.test.ts`, `frontend/tests/unit/simple-guide.test.ts`, `backend/tests/test_guide_quick.py`, e2e `simple.spec.ts`, `calculator.spec.ts` |
| AC32 | 【M】 (Dec 23, "Fabric list? Are your serious?" and "Yes, send the fix"; on two typed names, "Keep them apart") Settings hold one set of cutting values (maximum plies, roll length, cuttable width, end allowance, relaxation time, splice allowance, overproduction tolerance) and no list of fabrics, shown with the same role rules as every setting (read-only for Creator and Reader); a request that names a fabric type in the settings is refused, saying so. The fabric is a name typed on the order (a text field with no list in the full planner and on the quick screen), a label on the order and every export (CSV, XLSX, PDF, hand-off file) that selects no value: every fabric uses the one set. The label stays as typed in every language; only the untouched sample's Body (Cuerpo) and a run saved before Dec 23 read their fabric names in the page's language. Two typed names never share a spread and each gets its own roll count. A store saved with fabric types folds once, at start or when a version saved with them is first read, into a new settings version that takes the values of Body, else of the first in its list, its note naming every value another held that differed and a change to the site's tolerance (in the reader's language); a result saved before keeps its fabric types' values and shows what it used; a one-run change an older run kept by fabric type applies to the one set, unless two give one setting different values; Run again brings it back on the one set with a note that it now covers every line, and sends two that disagree as kept, so the backend refuses them until the person sets that setting. The sample keeps its own 40 plies while untouched, its fabric reading Body (Cuerpo). With the shipped values no figure changes: the full backend suite and every known-answer check pass with no expected figure edited (the tests that held the fabric list now hold the one set), and the sample, the guide's worked examples and 240 generated orders give the same output through main and this change. The Settings screen reads in English and Spanish, and at 360 px the cutting values fit, with 44 px controls and no text under 14 px | `backend/tests/test_one_set.py`, `backend/tests/test_old_store.py`, `backend/tests/test_api.py`, `backend/tests/test_names_taken.py`, `backend/tests/test_words.py`, `frontend/tests/unit/paste.test.ts`, `frontend/tests/unit/units-format.test.ts`, `frontend/tests/unit/guide-differs.test.ts`, `frontend/tests/unit/one-run-kept.test.ts`, `frontend/tests/unit/fabric-title.test.ts`, `frontend/tests/unit/names.test.ts`, e2e `calculator.spec.ts`, `shell.spec.ts` |
| AC33 | 【M】 (Dec 24, the owner's ask that the guide "properly reflect each and every portion of the app") The User Guide, in English and Spanish, has a section whose heading names each tab the app shows and whose text shows that tab's name in bold, names every role, and holds the same sections and blocks in both languages; its paragraphs show the on-screen names in bold, each one text the page shows, and the names of other sections in italics, and an unpaired asterisk fails | `frontend/tests/unit/guide-coverage.test.ts` |
| AC34 | 【M】 (Dec 24, "keep the order and proceed") Plan an order keeps the order being typed, saved or not, while the person moves to another tab and back: its lines, the mode (I have markers or Estimate markers), the run choices, the order's name, product and description, whether it is still the sample or a guide example, the site profile picked and the one-run changes. Coming back shows it as it was left, reads the profiles and settings again and figures the answer on them, and loads neither the last saved order nor the sample; lengths and one-run values with a unit typed before the units switch moved while away read in the page's units, as the switch converts them on the screen (AC35). It is kept for one person (solo, or the name signed in): another person signing in on the page never sees it, and signing out drops it, so the next sign-in, the same person's included, opens on the last saved order or the sample. It lives in the open page's memory only, so a reload starts as before. While it is still the sample, its words read in the page's language now, as Load sample order gives them. Save keeps it as it is, saved: coming back, the button still reads Saved and a second press saves no copy, until the order is edited, or until Settings saved a new version of the profile's settings meanwhile, when Save works again. Clear the order still asks first, and Load sample order still offers Undo; an Undo note the screen showed closes, without undoing, when the person moves to another tab. A guide example's Try it, Run again and Open the full planner replace it as they replace the order on the screen. Saved results, Settings and Accounts still open fresh each time, and no figure changes | `frontend/tests/unit/plan-kept.test.ts`, e2e `plan-kept.spec.ts` |
| AC35 | 【C】 (Dec 24, the separate review of pull request 19, under the owner's rule that the app must not show or send a wrong figure) On Plan an order, a one-run change whose setting carries a unit the switch converts (a length, or a rate per length) follows the units switch as the order's lengths do, on the screen and in an order kept while away: the same conversion, rounded to 6 decimals, a blank or unreadable value, a count and an on/off setting left as typed. A cuttable width of 60 in reads 152.4 cm, and the request carries width_in 60 in both units; back in US units it reads 60 in. Each one-run row shows its unit beside its name, in the page's units and words (none for a count, an on/off setting, a year or another unit the name already holds as a word: "Plan year", not "Plan year year"). Undo (a removed line, a paste, Clear the order, Load sample order) brings the order back in the units shown when it is pressed, converted the same way if the switch moved since the step it undoes: remove a line of 6 yd, switch to metric, Undo, and it reads 5.4864 m and is sent as 6 yd. Load sample order's Undo also brings back the one-run changes it replaced, with a kept fabric-type clash and its note. A units switch alone leaves a saved order saved (the button still reads Saved), as AC34 and the guide say for the units. Only the values the person meant are sent: a one-run value with a unit after a units switch, and a length brought back by Undo after one; every other figure is the same | `frontend/tests/unit/one-run-units.test.ts`, e2e `one-run-units.spec.ts` |
| AC36 | 【M】 (Dec 23, the public demo: "It doesn't matter if these do not save data. they should be good enough to allow the user to perform calculations on demand and allow the user to export its results. A single user should be capable of running multiple analysis at their will."; settings "Own run only, otherwise it would be very confusing for each user.") With the demo switch on (`CRC_DEMO=1`, README › *Public demo*), each browser is its own anonymous visitor, a PowerUser with no sign-in: its saved results, reading one, its exports and its last inputs are its own, another visitor's result answers 404 and a new visitor opens on the sample; the visitor's id lives in an HttpOnly, SameSite=Lax cookie (Secure on https) and never shows on screen or in an export. The app stays solo whatever mode the store holds; sign-in, accounts and the solo/team switch answer 403, and the page shows no Accounts tab. Saving settings or a site profile answers 403; Settings shows every value read-only with one line that values change for your own run only, and one-run changes keep working, marked, with the same figures as without the demo. The host names in `CRC_ALLOWED_HOSTS` are answered beside the loopback names, any other is refused. Every screen opens with the line "Public demo: nothing is kept. Run and export as many times as you like." ("Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera."), with a second short line under it, "What you type goes to this demo's server; other visitors don't see it." ("Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven."), both only with the switch on; the session tells the page `demo`, and the reports say "run on the public demo" for "run on this computer". Where the tab bar says who is using the app ("Solo mode · Admin" without the demo) it reads "Public demo · {role}" ("Demostración pública · {role}"), "Public demo · PowerUser" for every visitor; a saved result's Run by column names "Public demo" ("Demostración pública") and its saved-by line "on the public demo" ("en la demostración pública"), where without the demo they say "This computer" and "on this computer"; on the demo, Settings' read-only line reads "On the public demo these values can be changed for your own run only, under Changes for this run only in Plan an order." with no Save. On the page (two browser contexts on one demo backend) a run saved in one is not in the other's saved list, both demo lines show, there is no Accounts tab and Settings has no Save. Its limits (Dec 25): each client calculates, saves, lists and exports at most 60 times a minute, and previews at most 300 times a minute on a budget of its own, so quick editing never uses up the other (429 past either, the client being the last X-Forwarded-For address); at most two plan searches or PDF or XLSX exports run at once and the rest wait, up to 30 s, then hear the demo is busy (429); an order past 2,000 spreads, 5,000,000 units of search work, 20,000 lay shapes for one line or 50,000 for the order is refused with a message that names the demo (422), never planned another way, and a run past 2,000 spreads gets no PDF or XLSX; every known answer, golden case, guide example and the sample give the same figures under them, but for the guide's ply-height example, which the demo plans quick only (AC37); the demo keeps up to each visitor's last 50 runs and 5,000 in all, oldest out, with no last inputs left for a visitor with no run; the visitor cookie is always Secure and every answer carries `Strict-Transport-Security: max-age=31536000`. With the switch off the app is unchanged and `CRC_ALLOWED_HOSTS` is not read. Approval: AC36 and SETTLED 61 carry the owner's Dec 23 decisions quoted above, and the second line the owner's Dec 25 "Add a short second line" (2026-12-25), and its limits the owner's "Audit first" (2026-12-25); the agent's own choices, open to the owner: the usted form of the Spanish lines ("Calcule y exporte cuantas veces quiera", "Lo que escriba"), the visitor cookie lasting one browser session (no expiry set), the tab-bar and Run by wording above, and the Settings line's wording | `backend/tests/test_demo.py`, `frontend/tests/unit/demo.test.ts`, e2e `demo.spec.ts` |
| AC37 | 【M】 (Dec 19 decisions, Dec 25 "Quick plan on demo") In estimate mode the joint ply-height search plans each fabric and color group's lines together: its plan replaces the quick plan only when it has fewer spreads, or as many with fewer pieces over, or as many of both with fewer spreads under the preferred lowest ply height; it never has more spreads than the quick plan, keeps every rule the quick plan keeps (maximum plies, table length, exact quantities with overproduction off, the group's tolerance with it on, one style a spread when styles are kept together) and, on the same machine, gives the same plan for the same order whenever it finishes inside the order's one 30 s cap. Among plans those three keys cannot tell apart it leans to the run's own tie-break: the highest lowest ply height, then the fewest marker yards in all (standing in for the longest lay, which the packing settles), or the reverse with shortest lays first. A search the 30 s cap cuts short keeps what it found with a line saying so; one a newer edit replaced stops at once; one that cannot finish leaves the quick plan with a line saying so. The published sweatshirt case at 3% (Fibres & Textiles in Eastern Europe 28(1), 2020) gives the paper's two markers, S1 M1 L6 XL8 XXL4 at 38 plies and S3 M10 L7 at 31, 1,380 pieces for 1,378, against 3 spreads in the quick plan; cut exactly it keeps its 3 spreads; an order of 13 lines plans in under 30 s. The live answer gives the quick plan first (`plan=quick`) and the searched plan after, with a line saying how many spreads it saved, in English and Spanish; a saved run is the searched plan; known markers are never searched; the public demo shows the quick plan with a line saying the search can give a better plan on your own computer, and its figures otherwise equal the app's (the guide's example in *Plan ply heights across sizes* gives 2 spreads there and 1 in the app). With the shipped values, every known answer, golden case and guide example that already passed gives the same figures | `backend/tests/test_engine_joint.py`, `backend/tests/test_demo.py`, `backend/tests/test_guide.py`, `frontend/tests/unit/plan-search.test.ts`, e2e `calculator.spec.ts` |
| AC15 | Unreadable input, run limits, wrong sign-in tries, the security headers, export text that starts like a formula and requests for another host name are each handled as S7 and *Where data goes* say; the body cap, plain order lines, the cut name, the saved list's own columns and the guard on every workbook cell as S7's Dec 25 line says | `backend/tests/test_security.py`, `backend/tests/test_hardening.py`, `backend/tests/guardians/test_workbook_text_goes_through_the_formula_guard.py` |

Capacity shows in the result's headline, its capacity table, the PDF and the hand-off file from one calculation
(`engine/calc.py`); AC1 and AC10 check that they agree.

## Known-answer checks

| Input | Expected | Tolerance | Source |
|---|---|---|---|
| Worked example, made-up order (4,800 pieces, 60 per marker, 8.00 yd, 40 plies max, 72 in perimeter, cutting crew 2, support crew 1, 2 plotters at 80%, flat $12/h and $1/yd) | 80 repeats, 2 spreads, 40 plies; 644.4 yd; 5 rolls; 433.95 cutting crew min and 49.99 support crew min; 0.565 shift; 48,846 pieces and 814 plies per week at 46 h; 42,475 and 708 at 40 h; $112.79; $0.0235 a piece. With support crew 0: 483.94 crew min, 0.63 shift, 43,800 and 730 at 46 h | exact, at the shown decimals | approved spec, *Time, cost and capacity formulas* |
| 100 pieces at 2 per marker (0.375 yd a piece) | 100 pieces cut in one spread | exact | approved spec, *Lay plan logic* |
| Lay plan notes, sample 1: 220 pieces at 0.45 yd, 9 yd table, no end allowance | 11 plies × 20 pieces on a 9.0 yd lay, 220 cut | exact | approved spec; inputs worked back from its stated answer |
| Sample 3, Item 3 alone: 150 pieces at 0.40 yd, 20 yd table, 20 plies max | 15 plies × 10 pieces on 4.0 yd | exact | approved spec; inputs worked back |
| Sample 3, Item 2 alone: 200 pieces at 0.45 yd | 20 plies × 10 pieces on 4.5 yd | exact | approved spec; inputs worked back |
| Mixed marker, made up: 100 pieces of size S at 2 per marker and 120 of size M at 3 per marker, one 6 yd marker named M1 | 50 repeats, 2 spreads of 25 plies, size M cuts 150, 302.78 yd | exact, at the shown decimals | the guide's second worked example, by the formulas above |
| Lay plan notes, sample 2 (1,500 pieces in 3 spreads of 20 plies) | left out: the spec gives no inputs, and none work back exactly | — | 【M】 2026-12-16: "Use what is available" |
| Sample 3, Items 1, 4, 5 and 6 | left out: their inputs do not work back exactly from the stated plans | — | as above |
| Private reference order | every time and cost line of its reference | exact, to the cent | private folder, outside the repo |

## Where data goes

Nothing leaves the machine, as far as the code paths (the backend's routes and the page's calls) and the dependencies
(`backend/requirements.txt`, `frontend/package.json`) show. The backend listens on 127.0.0.1 only (the public demo's
start command binds 0.0.0.0 behind the host's proxy: README › *Public demo*). Settings, accounts and saved results stay
in one SQLite file on the machine (`backend/data/`, not committed). Exports are files the user downloads. Without the
demo, the backend answers only the host names 127.0.0.1, localhost and [::1], so a web page that points its own
domain at this machine can't reach the data through the browser, and every answer carries security headers (a content
security policy that allows only the app's own scripts, no framing, no content sniffing).

The quick answer keeps its last order (the marker length, garments per marker and fabric name, the cut details, each color's pieces, the due date and
whether it is still the sample) in this browser's own storage on this computer, one order per person (solo, or the
name signed in), as the page keeps its language and units; nothing of it is sent anywhere until the page asks the
backend for its answer. Plan an order keeps the order being typed in the open page's memory only, for the person who
typed it, while they move between tabs; a sign-out or a reload of the page drops it (AC34).

On the public demo (`CRC_DEMO=1`, AC36) the backend runs on a hosted server instead: what a visitor types goes to the
demo's server; on the demo's free host, which loses its disk when it sleeps, restarts or redeploys, a visitor's runs and
last inputs are kept only until then, and the demo keeps up to each visitor's last 50 runs. They are not shown to other visitors, since each browser is its own anonymous visitor with its own saved results, exports and last
inputs. The demo also answers the host names in `CRC_ALLOWED_HOSTS`. Without the switch none of this applies.

## Out of scope

Nesting pieces on fabric (only the time to nest a new marker is counted), weekly table load, the sequence view, and any
live connection to a core app beyond the JSON hand-off file.

## Stack and deployment

Follows Calculator conventions note v1.4.
Delivery rung: 1 user space, no admin (a local backend and the page in a browser); the public demo (AC36) runs the same
backend as a hosted web service (README › *Public demo*).
Licence: MIT (decided by Manuel, 2026-12-16).
Interface language: English and Spanish on the page; US spelling.
Platforms: tried on Linux (Python 3.13, Node 22). The browser tests are written for Chromium and wait for a run on the owner's Mac.
Web interface: follows the visual standard, from the web starter in the owner's foundation repository.

Backend FastAPI with one SQLite file through SQLAlchemy (no SQLite-only features), and HiGHS (MIT licence, through
`highspy`) for the joint ply-height search; page Vue 3 with Vite. Ports 8713 for
the backend and 5713 for the page. Defaults ship as a seed of placeholders (`backend/seed/settings.json`) and load
into the store on first run; the store is never committed.

## Calculation reference (approved spec, word for word)

Where this section says nothing published or public was found, it means in the web searches behind its sources [1] to
[11], listed under *Decisions and sources*.

### Inputs and defaults

Inputs come in three layers. The first two are **settings**: the configurator sets them once and everyday users only pick from them. The third is **everyday input**, entered per run. "Who sets it" below says which. Lengths show in yards and inches by default; a metric switch shows meters and centimeters, and the math converts inside (conventions note, section 7).

#### 1. Site profile (one per cutting room; ships with "Site A" and "Site B" examples)

| Setting | Unit | Starting default | Who sets it | Source and check | Note |
|---|---|---|---|---|---|
| Shift hours per day | h | 8 | Configurator | Site setting [1] |  |
| Hours per week | h | Legal maximum for the plan year: 46 (2027), 44 (2028), 42 (2029), 40 (2030 on) | Configurator | Mexico’s labor law, art. 59 [11] | One named setting, decided 2026-12-16, same as harness. A PowerUser or Admin can lower it to 40 for areas that schedule 5 × 8. Working days per week = hours per week ÷ shift hours (46 ÷ 8 = 5.75 in 2027). |
| Efficiency | % | 80 | Configurator | Site setting [1] | applied to available crew and plotter hours |
| Table length | yd | 12 | Configurator | Site setting [1] | longest lay the table takes |
| Tables | count | 1 | Configurator | Site setting [1] | table hours are checked only when relaxation is on |
| Cutting crew | people | 2 | Configurator | Site setting [1] | spreads, loads rolls and cuts (split from the support crew, Dec 22) |
| Support crew | people | 1 | Configurator | Manuel, 2026-12-20: owner's estimate, one support person beside a cutting crew of two | bundles, numbers, racks and tickets the stacks, handles the plotter and makes new markers; 0 puts that work on the cutting crew |
| Plotters | count | 2 | Configurator | Manuel, 2026-12-15: owner's estimate, two plotters per six 30 yd tables | plotter hours = plotters × shift hours × efficiency |
| Spreading, cutting, handling rates | $/h | 12 (flat public placeholder) | Configurator only, hidden from everyday users | Manuel, 2026-12-16: the public version uses flat round rates; real rates stay private |  |
| Marker making rate | $/h | 12 (flat public placeholder) | Configurator only, hidden | Manuel, 2026-12-16: flat round rate | used only when marker making is on |
| Marker paper and printing cost | $/yd | 1.00 (flat public placeholder) | Configurator only, hidden | Manuel, 2026-12-16: flat round value; the real cost stays private |  |
| Marker making (nesting) | min per new marker | off; no value until set | Configurator | Manuel, 2026-12-16 (definition); no value yet, flagged | arranging existing pattern pieces into a marker, by software or by hand, through to the plotter queue. Counted only for lines marked new marker; a fixed marker file only opened and printed counts 0 (plotter handling covers it) |
| Plotter speed | min/yd | 2.0 | Configurator | Owner's estimate [1]. Differs: a current plotter is rated 70 to 100 m²/h [9], about 0.8 to 1.2 min/yd at 60 in | plotter time, not crew time (decided 2026-12-15) |
| Plotter handling | min per marker job | 3 | Configurator | Manuel, 2026-12-15; estimate, flagged until timed | selecting and queuing the file, paper in and out, delivery to the table; charged to the support crew at the handling rate |
| Spreading, fixed part (a) | min/ply | 0.3627 | Configurator | Manuel, 2026-12-15 (0.36 + 0.03 split); estimate, flagged until a short and a long lay are timed. Published: 1.2 min/ply [8] and 1.8 min/ply [7]; [4] grows with lay length | a + b × L gives 0.651 min/ply, the owner's earlier per-ply estimate, on a lay of about 9.6 yd |
| Spreading, per yard (b) | min/yd | 0.03 | Configurator | Same as (a) | about 33 yd/min along the table |
| Roll loading | min/roll | 8 | Configurator | Owner's estimate [1]. Differs: one timed case puts a roll on the stand in 1.35 min [8]; another spreads a whole roll in 3 to 5 min [10] | rolls counted per fabric and color group (decided 2026-12-15) |
| Cutting | min/in of perimeter | 0.04 | Configurator | Owner's estimate [1]. No published value per inch found; [7] gives 45 min for a 100-ply lay; [3] and [4] confirm it is per spread | per spread, same for 10 or 40 plies |
| Drill hole | min/hole | 0.0414 | Configurator | Owner's estimate [1]; nothing published found |  |
| Bundling and sorting | min/stack | 0.25 | Configurator | Owner's estimate [1]; [3] counts it per marker, with no value |  |
| Numbering, top and bottom ply | min/stack | 0.0333 | Configurator | Owner's estimate [1] | default ticketing is per stack (decided 2026-12-15) |
| Ticketing per piece | min/piece | 0.014 | Configurator | From [7], 70 parts per minute; flagged until timed (Manuel, 2026-12-15) | added to stack time only when an order picks per-piece ticketing |
| Racking | min/stack | 0.0833 | Configurator | Owner's estimate [1]; nothing published found |  |
| Overproduction tolerance | % | 3 | Configurator | Manuel, 2026-12-15; agrees with [5] (3, 5 or 7%) | site value; an item may carry its own (one value for every fabric since Dec 23) |

#### 2. Cutting values (one set per site, the same for every fabric; Dec 23)

Until Dec 23 these were kept per fabric type, in a list per site; since then they are one set among the site's
settings, with the values the list shipped with, and the fabric is a name typed on the order (AC32).

| Setting | Unit | Starting default | Who sets it |
|---|---|---|---|
| Maximum plies | count | 32, from 1 up to 500 (the worked example uses 40) | Configurator |
| Roll length | yd | 150 | Configurator |
| Cuttable width | in | 60 | Configurator |
| End allowance | in at each end of a ply | 1, so 2 in per ply (owner's estimate, Manuel 2026-12-15; [6] gives up to 2 cm at each end) | Configurator |
| Relaxation time | h per spread | 0, which means off (Manuel 2026-12-16: on only where a fabric needs it; no value yet) | Configurator |
| Splice allowance | on/off | off (Dec 19) | Configurator |
| Overproduction tolerance | % | 3, the site's value above (Manuel 2026-12-15: it varies by product and material; an item may carry its own) | Configurator |

#### 3. Order lines (one row per item, size and color)

| Field | Unit | Required | Who sets it |
|---|---|---|---|
| Product or style, and description (【M】 Dec 22) | text, up to 120 and 240 characters, one line each | no | Everyday user; what the numbers are for, labels that the calculation does not read (`test_product.py`) |
| Item, size, color, fabric type (a name typed on the order, Dec 23: it groups the lines and selects no value) | text | yes | Everyday user |
| Quantity | pieces | yes | Everyday user |
| Pieces per marker and marker length, or yards per piece if no marker exists yet | count, yd | one of the two | Everyday user |
| New marker needed (nesting from existing patterns) | yes/no | default no; counted only when marker making is on | Everyday user |
| Panels per piece | count | default 1 | Everyday user |
| Perimeter per piece | in | for cutting time | Everyday user |
| Drill holes per piece | count | default 0 | Everyday user |
| Allow grouping with other items | yes/no | default yes | Everyday user |
| Overproduction tolerance for this item | % | optional; blank uses the site's | Configurator |

**Run choices (everyday user):** site profile, overproduction allowed (default no), ticketing per stack (default) or per piece for new products and high-mix, low-volume orders, the tie-break among plans with the fewest spreads and extra pieces ("More plies per spread", the default, or "Shorter lays"), and the planning horizon in days. *(Dec 19 update: the horizon is counted in shifts, 1 to 5, and in estimate mode the run also chooses to keep a style family together, on by default; `docs/SETTLED.md` 30 and 45.)*

**Rules for the two tiers**

- An everyday user sees the value of every time standard and site setting but cannot change it, not even for one run; crew and shift hours included (confirmed by Manuel, 2026-12-16). The run choices above are the only per-run changes an everyday user makes. PowerUser and Admin may change any setting for one run, and the result marks each such change (conventions note, section 4).
- **Rates and cost (decided by Manuel, 2026-12-14):** only PowerUser and Admin see and change labor rates, marker cost and cost per piece. Creators and Readers run on those values as defaults without seeing them, on screen or in exports.
- Every result records the profile and the settings version it used, and lists each value that differs from the default and each one-run change (rates shown only to PowerUser and Admin), so a configurator can trace any number.
- Every saved change to a setting makes a new settings version, recorded with who made it and when, so results from before and after can be told apart.

Two tiers are enough for this calculator. Account administration is the only further level, and it belongs to the app's Admin role, not to the calculator's variables.
### Lay plan logic and grouping

**Two input modes****, both from the start** (decided 2026-12-16). Known markers: the user gives pieces per marker and marker length. Estimate: for quotes where no marker exists yet, the user gives yards per piece and the app works out how many pieces fit on a lay (as in the owner's lay plan notes). Both modes end in the same list of spreads, so the time and cost formulas below do not care which mode was used.

**Grouping rule.** Order lines are grouped by fabric and color, the fabric being the name typed on the line (compared as the line sends it, spaces at either end trimmed by the page, case kept). Colors and fabrics are never mixed in one spread. Inside a group, lines marked "allow grouping" may share a spread; a line marked "no" gets spreads of its own.

**Known markers mode (per line):**

```math
\text{repeats} = \lceil Q / s \rceil,\quad \text{spreads} = \lceil \text{repeats} / P_{max} \rceil,\quad \text{plies per spread} = \lceil \text{repeats} / \text{spreads} \rceil
```

where Q is quantity, s is pieces per marker and P_max is the site's maximum plies, the same for every fabric. Output pieces are s × plies × spreads, so overproduction is shown, never hidden.

**Estimate mode (per group).** For each line, the app searches combinations of bites (pieces placed along one ply) and plies:

- A bite set fits when its lay length (sum of yards per piece × pieces per ply, plus end allowances) is no longer than the table.
- Plies are never above the maximum plies.
- With overproduction off, pieces per ply × plies must equal the quantity exactly; any remainder goes to a second, shorter spread.
- With overproduction on, a combination may exceed the quantity by up to the tolerance.
- Candidates are ranked: fewest spreads first, then least overproduction, then the chosen priority (more plies, or shorter lay).
- Lines of the same group that land on the same ply count are packed into shared spreads, longest first, until the table is full (first fit, decreasing).
- The group's search starts from more than one plan (each tie-break's own best per line, and where the other tie-break's search settles) and keeps the best by this ranking, so either tie-break finds the fewest spreads the other one finds (owner's decision, Dec 17, 2026).
- Then the joint ply-height search (Dec 25, AC37): for each ply height, how many spreads are laid at it and how many pieces of each line they carry, so that pieces cut for a line = sum over its spreads of ((pieces per ply) × (plies)). It ranks by the same first three keys (fewest spreads, then fewest pieces over, then fewest spreads under the preferred floor), then leans to the run's own tie-break (the highest lowest ply height, then the fewest marker yards in all, or the reverse), starts from the quick plan and replaces it only when it ranks better on the first three. Its pieces are packed into the spreads it counted so that the longest lay at each height is as short as the search finds; where they do not pack, it runs again with one longest piece to spare in each spread at that height.

This replaces an earlier rule of filling the table first, which missed exact answers: 100 pieces at 2 per marker came out as 102, while 5 bites × 10 plies gives exactly 100.

**Worked example** (sample 3 of the owner's lay plan notes, generic names; table 20 yd, max 20 plies).

| Group | Overproduction | Spreads |
|---|---|---|
| Black | allowed | 1 spread, 20 plies, 16.95 yd: Item 1 × 25 per ply, Item 5 × 10, Item 3 × 8 (10 pieces over, within 3%) |
| Black | not allowed | 2 spreads: 20 plies, 13.75 yd (Items 1 and 5); 15 plies, 4.0 yd (Item 3, 10 per ply) |
| Blue | not allowed | 2 spreads, both exact: 20 plies, 19.65 yd (Items 6 and 4); 20 plies, 4.5 yd (Item 2) |

The notes' original answer for this sample had a 25-ply black spread above the 20-ply maximum, and a blue lay of 16.2 yd whose parts add to 16.5 yd. The proposed blue plan uses 483 yd of fabric against 487.5 yd in the notes.

Sample 1 of the lay plan notes (220 pieces) solves exactly as 11 plies × 20 pieces per ply on a 9 yd lay; with overproduction and maximum plies it gives 15 × 15 = 225 (+2.3%), which matches the notes.
### Time, cost and capacity formulas

For each spread i: plies p_i, lay length L_i (yd), pieces per ply s_i, panels per piece k, perimeter per piece c (in), holes per piece h. Totals sum over spreads.

```math
\begin{aligned}
L_i &= M_i + 2e/36 \quad (M_i = \text{marker length, yd};\ e = \text{end allowance, in}) \\
\text{Fabric (yd)} &= \textstyle\sum_i p_i L_i \\
\text{Rolls} &= \textstyle\sum_g \lceil \text{Fabric}_g / \text{roll length} \rceil \quad (g = \text{fabric and color group}) \\
T_{print} &= \textstyle\sum_i M_i \times \text{plotter min/yd} \quad (\text{plotter time}) \\
T_{plot\,handle} &= \text{marker jobs} \times \text{min/job} \quad (\text{one job per spread}) \\
T_{nest} &= \text{new markers} \times \text{min/marker} \quad (\text{optional, off by default}) \\
T_{spread} &= \textstyle\sum_i p_i \,(a + b L_i) \\
T_{load} &= \text{Rolls} \times \text{min/roll} \\
T_{cut} &= \textstyle\sum_i s_i \, c \times \text{min/in} + \sum_i s_i \, h \times \text{min/hole} \\
T_{handle} &= \textstyle\sum_i s_i \, k \times (\text{bundle} + \text{number} + \text{rack}) \; [+\, N k \times \text{min/piece if ticketed per piece}] \\
T_{crew} &= T_{spread} + T_{load} + T_{cut} + T_{handle} + T_{plot\,handle} \\
T_{cutting\,crew} &= T_{spread} + T_{load} + T_{cut} \quad (\text{all of } T_{crew} + T_{nest} \text{ when the support crew is 0}) \\
T_{support} &= T_{handle} + T_{plot\,handle} + T_{nest} \quad (\text{0 when the support crew is 0}) \\
H_{table} &= \textstyle\sum_j \big(R_j + \tfrac{T_{spread,j} + T_{load,j} + T_{cut,j}}{60 \times \text{cutting crew}}\big) \quad (\text{only when relaxation is on};\ R_j = \text{relaxation hours of spread } j)
\end{aligned}
```

Cutting and handling are per spread, not per ply: a knife follows the same perimeter whether the stack has 10 or 40 plies, and one stack is bundled, numbered and racked as one.

```math
\begin{aligned}
\text{Labor cost} &= \tfrac{T_{spread} + T_{load}}{60} r_{spread} + \tfrac{T_{cut}}{60} r_{cut} + \tfrac{T_{handle} + T_{plot\,handle}}{60} r_{handle} + \tfrac{T_{nest}}{60} r_{marker} \\
\text{Marker cost} &= \textstyle\sum_i M_i \times \text{\$/yd} \\
\text{Cost per piece} &= (\text{Labor cost} + \text{Marker cost}) / N \\
\text{Crew hours/day} &= \text{shift hours} \times \text{cutting crew} \times \text{efficiency} \\
\text{Support hours/day} &= \text{shift hours} \times \text{support crew} \times \text{efficiency} \\
\text{Plotter hours/day} &= \text{shift hours} \times \text{plotters} \times \text{efficiency} \\
\text{Table hours/day} &= \text{shift hours} \times \text{tables} \\
\text{Days of cutting} &= \max\!\left(\tfrac{T_{cutting\,crew}/60}{\text{crew hours/day}},\ \tfrac{T_{support}/60}{\text{support hours/day}},\ \tfrac{T_{print}/60}{\text{plotter hours/day}},\ \tfrac{H_{table}}{\text{table hours/day}}\right) \\
\text{Crew needed} &= \left\lceil \dfrac{T_{crew}/60}{\text{shift hours} \times \text{horizon days} \times \text{efficiency}} \right\rceil \\
\text{Working days/week} &= \text{hours per week} / \text{shift hours} \\
\text{Pieces per week} &= N \times \dfrac{\text{working days/week}}{\text{Days of cutting}} \\
\text{Plies per week} &= \textstyle\sum_i p_i \times \dfrac{\text{working days/week}}{\text{Days of cutting}} \\
\text{Per hour} &= \text{per week} / \text{hours per week}
\end{aligned}
```

N is pieces cut. Printing runs on the plotter, its own resource (decided 2026-12-15): its minutes are checked against plotter hours, not added to crew hours, and not labor-costed, because the marker $/yd covers the machine. The people around the plotter are counted in plotter handling, charged to the support crew. Days of cutting is set by whichever of crew, plotters or tables (when relaxation is on) runs out first. Capacity per week and per hour is stated in output units, pieces and plies, for the order’s own mix; hours stay visible as the working detail, and efficiency is the one named reduction, applied once (conventions note, section 4). *(Dec 19 update: the page and the exports show cutting hours = (the larger of the crew, plotter and table shifts) × (shift hours) in place of days of cutting, and no crew needed: the crew is fixed, and past the horizon the result says how many hours and extra shifts the order takes; `docs/SETTLED.md` 36 and 45. Pieces per week = (pieces cut) × ((hours per week) ÷ (shift hours)) ÷ (shifts needed), which gives the same figures as above.)* *(Dec 22 update: the crew term is two terms, the cutting crew's
T_cutting crew over its hours per shift and the support crew's T_support over its own; the shifts needed are the
largest of the cutting crew, support crew, plotter and table shifts; AC23.)*

**Worked example, made-up order** (4,800 pieces, 60 per marker, 8.00 yd marker, 40 plies maximum, 72 in perimeter per piece, one fabric and color group, cutting crew of 2, support crew of 1 (Dec 22) and 2 plotters at 80%; today’s defaults: 1 in at each end of a ply, 3 min of plotter handling per marker, ticketing per stack, marker making and relaxation off; flat $12/h and $1/yd):

| Step | Result |
|---|---|
| Repeats, spreads, plies | 80, 2, 40 |
| Fabric, rolls (lay 8.00 + 2/36 = 8.0556 yd; 150 yd rolls) | 80 × 8.0556 = 644.4 yd, 5 rolls |
| Printing (plotter) | 2 × 8.00 × 2 = 32.0 min |
| Plotter handling | 2 × 3 = 6 min |
| Spreading | 80 × (0.3627 + 0.03 × 8.0556) = 80 × 0.60437 = 48.35 min |
| Roll loading | 5 × 8 = 40 min |
| Cutting | 2 × 60 × 72 × 0.04 = 345.6 min |
| Handling | 120 stacks × 0.3666 = 43.99 min |
| Crew time | 483.94 min = 8.07 h: cutting crew 48.35 + 40 + 345.6 = 433.95 min; support crew 43.99 + 6 = 49.99 min *(Dec 22)* |
| Available per day | crew 8 × 2 × 0.8 = 12.8 h; plotters 8 × 2 × 0.8 = 12.8 h; support crew 8 × 1 × 0.8 = 6.4 h *(Dec 22)* |
| Days of cutting | 0.63 of one day, set by the crew (plotters 0.04). *Dec 22: 0.565 of a shift, 4.52 cutting hours, set by the cutting crew (support crew 0.13, plotters 0.04).* |
| Capacity for this mix (2027 plan year, 46 h week) | 4,800 × 5.75 / 0.6301 = 43,800 pieces or 730 plies per week; 952 pieces or 15.9 plies per shift hour. At 40 h (5 × 8): 38,087 pieces or 635 plies per week. *Dec 22: 4,800 × 5.75 / 0.5650 = 48,846 pieces or 814 plies per week; 1,062 pieces or 17.7 plies per shift hour; at 40 h, 42,475 or 708. A support crew of 0 gives the figures before this note.* |
| Crew needed, 1-day horizon | 2 *(no longer shown since Dec 19: the crew is fixed)* |
| Cost per piece (flat $12/h, $1/yd) | 0.0235 (labor 96.79 + marker 16.00 = 112.79 over 4,800) |

The order above is made up for the public spec. The pass bar is a private check: a real order, run with end allowance and plotter handling at 0, reproduces every time and cost line of its reference to the cent; that order, its rates and its results live only in an unshared folder in Manuel’s personal Google Drive. The one designed difference from the reference is days of cutting, because printing now sits on the plotter. Three findings:

- The reference uses 0.651 min per ply for every marker length, short or long. Split as 0.3627 per ply plus 0.03 per yard, it keeps that value on its usual lay length and grows to about 1.0 min on a 21 yd lay.
- The agreed fixed part was 0.363, rounded. Stored that way it puts the private cost check one cent off, so the spec keeps 0.3627, the same split unrounded.
- Rolls are counted per fabric and color group, so an order with pocketing, contrast and fusible beside the main body loads rolls for each.
### Outputs and how it plugs in

**Outputs**

- **Cut plan, grouped by fabric and color:** each spread with plies, lay length, items and pieces per ply, pieces cut, pieces over the order. Exact matches are marked; overproduction is shown per line and in total.
- **For the BOM:** fabric yards per piece and per order, marker yards per piece, rolls per fabric and color.
- **For capacity planning:** capacity in output units, pieces and plies per week and per shift hour for the order’s mix; as the working detail, crew hours by activity (spreading, loading, cutting, handling, plotter handling), plotter hours for printing, marker making hours when on, and table hours when relaxation is on, per spread and in total; days of cutting, set by whichever of crew, plotters or tables runs out first; crew needed to finish within the chosen horizon; share of one day, one week and the horizon (1 to 5 days, as in the 2023 sheet). *(Dec 19 update: cutting hours and shifts in place of days, no crew needed, a horizon of 1 to 5 shifts; `docs/SETTLED.md` 36 and 45.)*
- **Cost (PowerUser and Admin only):** labor by activity, marker, total and per piece.
- **Assumptions:** the site profile, the settings version, each value that differs from the default, and any one-run change by a PowerUser or Admin, marked.
- **Export:** CSV, XLSX and PDF for people, plus the JSON hand-off file, all copies of a saved result (conventions note, section 6). The cut plan keeps an earlier prototype's data shape (color, grouping, spreads with plies, length and products). A Creator's or Reader's export carries no rate or cost columns, in any format; the hand-off file carries none, whoever exports it.

**How it plugs into the sequence**

The calculator is one block among four. Each block takes order lines and returns minutes per piece by activity, so a planner can line up the blocks of a product's route:

| Block | Takes from the order | Gives back |
|---|---|---|
| Cutting room (this spec) | items, quantities, markers or yards per piece | cutting minutes by activity, pieces and plies per week, fabric and marker yards |
| Embroidery | items, designs | embroidery minutes |
| Sewing thread consumption | operations, seam lengths | thread per piece, cones |
| Wire harness | circuits | harness minutes, materials |

The shared contract is the conventions note’s JSON hand-off file, written from a saved result: work lines for capacity planning (area, step, resource, driver such as plies, spreads, rolls or stacks, count, minutes per unit, minutes, source tag) and material lines for the BOM (fabric yards per fabric and color, marker paper yards). It carries minutes and quantities only, never rates or cost per piece, whoever exports it; a later sequence view or core app applies its own rates. The cutting room writes one work line per activity, not one for the room, because that is the point of this calculator: cutting is not a single step. *(Dec 31 update, approved by the owner that day, "Yes, that is fine.": the file also carries the capacity answer the page shows, in one optional `capacity` block, copied from the saved result with no new arithmetic: pieces and plies a week at the order's mix, pieces an hour, the hours a week used, the resource that limits the order and the planned efficiency setting used, never a rate or a cost; a file with it is format version 2, conventions note v1.4. A core app that reads it takes precedence and may answer differently with its own variables, which does not make this calculator wrong.)*

Optional: table load per week. With several orders, each spread can be placed on a table by day, to show the hours used against tables × hours available. This is a second phase, not part of the first build.
### Decisions and sources

**Manuel’s decisions** (all settled by 2026-12-16)

- Spreading time: settled 2026-12-15. 0.36 min per ply plus 0.03 min per yard, stored as 0.3627 so the private check holds; flagged until a short and a long lay are timed.
- Real values in a public repo: settled 2026-12-16, correcting the 2026-12-15 reading. The logic and reasoning are public. Rates are placeholders (flat $12 an hour) that each user replaces, since every prospect or project is costed on its own criteria. Time standards (minutes) stay public under generic names. Sample orders in the public spec are made up; real orders and rates stay private, used only as the check that the formulas reproduce them. Public wording: settled 2026-12-17. No mention of the private source documents; their values are labelled the owner's estimates.
- Overproduction tolerance: settled 2026-12-15. 3%, configurable per product and material. Raised with it: end allowance 1 in at each end of a ply, owner's estimate, configurable per fabric type (one site value since Dec 23).
- Roll loading: settled 2026-12-15. Rolls per fabric and color group.
- Plotter: settled 2026-12-15. Its own resource at 2.0 min/yd, plus 3 min of handling per marker job by the support crew (flagged); the number of plotters is a site setting.
- Handling: settled 2026-12-15. Per stack by default; per piece as an order choice, adding 0.014 min per piece (flagged).
- "Parity" grouping in an earlier prototype: dropped 2026-12-15. Grouping is by fabric and color, with Allow grouping per item.
- Input modes: settled 2026-12-16. Both from the start: known markers (length and pieces per marker) and an estimate mode for quotes where no marker exists yet.
- Optional fields: settled 2026-12-16. Both, off by default. Marker making is the nesting step: arranging existing pattern pieces into a new marker, by software or by hand, through to the plotter queue; a fixed marker file only opened and printed counts 0. Relaxation is there to size cutting table capacity, not labor; fabric relaxes spread on the cutting table, so its hours come out of table hours.
- Settings for everyday users: settled 2026-12-16. Creators and Readers cannot change any setting, crew and shift hours included; only PowerUser and Admin change them, the same rule as the other calculators.
- Cost visibility: settled 2026-12-14. Only PowerUser and Admin see and change rates and cost; other users run on them as defaults.
- Weekly hours: settled 2026-12-16, same as harness. The default is Mexico’s legal maximum for the plan year, one named setting that a PowerUser or Admin can lower to 40. The private check runs at a 40 h week (8 × 5) as a one-run setting.

**Sources** (free; retrieved 2026-12-14)

1. The owner's own estimates, earlier tools and lay plan notes: the source of every default marked "Owner's estimate" or "Site setting".
2. Textile Apex, cutting lay and spread planning calculator: plies, lays, end allowance, plies per roll. https://textileapex.com/cutting-lay-spread-planning-calculator/ (gives no default values or sources)
3. Online Clothing Study, how to calculate cutting SAM: spreading per layer, straight knife time the same for 10 or 100 plies, bundling per marker. https://onlineclothingstudy.com/2012/08/how-to-calculate-cutting-sam.html (method only, no values)
4. Upendra, Kaluarrachchi, Weerasekara and Ratnayake (2013), Developing a System to Calculate Cutting Process Time of Garments, University of Moratuwa: lay time and cutting time each linear in length. https://uom.lk/sites/default/files/eru/files/eru201305.pdf (units of its constants not stated; not verified against our values)
5. Online Clothing Study, how to calculate size-wise cut quantity: extra cut such as 3, 5 or 7%. https://www.onlineclothingstudy.com/2013/05/how-to-calculate-size-wise-cut-quantity.html
6. My Textile Notes, fabric losses during spreading: end loss up to 2 cm at each end, 1 to 2% of fabric. https://mytextilenotes.blogspot.com/2012/10/fabric-losses-during-spreading.html
7. Textile Learner, productivity improvement techniques in cutting room: 100 plies spread in 3 h, 45 min to cut that lay, 70 parts numbered per minute. https://textilelearner.net/?p=9883 (one example, fabric and marker not fully stated)
8. UTFPR (Brazil, in Portuguese), time study of automatic spreading of cotton knit: 1 min 12 s per ply, 1 min 21 s to place a roll, 2 min 10 s to lay the marker on the table. https://repositorio.utfpr.edu.br/jspui/bitstream/1/25570/1/temposmetodosindustriaconfeccoes.pdf (a 100 cm lay, one plant)
9. Audaces Jet Lux plotter, product page: 70 to 100 m²/h. https://audaces.com/en/products/jet-lux (maker's rating, not a measured shop time)
10. UNI Nicaragua thesis (in Spanish): "El tendido de un rollo puede demorar de tres a cinco minutos". https://ribuni.uni.edu.ni/3360/1/94033.pdf (one line, no study behind it)
11. Mexico, Ley Federal del Trabajo, art. 59 and the second transitory of the 2026 reform: the weekly maximum falls from 48 h to 46 h in 2027, 44 h in 2028, 42 h in 2029 and 40 h in 2030, each from 1 January. https://www.diputados.gob.mx/LeyesBiblio/ref/lft/LFT_ref52_01may26.pdf (official text, retrieved 2026-12-16)

Nothing public was found for drilling, racking, bundling per stack, or cutting time per inch of perimeter; those stay the owner's estimates.

## Open questions

- [x] D1 — Sample 1 with overproduction on: the ranking this spec sets (fewest spreads, then least overproduction)
  gives the exact 11 × 20 = 220, while the sample's text says 15 × 15 = 225 matches the notes · options:
  A) keep the ranking, 220 (built) B) with overproduction on, rank more plies before least overproduction, 225 ·
  recommended: A, because the ranking is this spec's rule and 220 cuts no extra pieces · waits on it: nothing built. · **answered 2026-12-17 by the owner: A, keep 220.** "I think in real life both scenarios are correct and acceptable, usually driven by the marker configuration. Keep 220 as that rule is the one most repeated verbally in the floor."
- [x] D2 — Table hours need roll loading per spread, but rolls are counted per fabric and color group · options:
  A) share the group's loading minutes among its spreads by their fabric yards (built) B) share them by plies ·
  recommended: A · waits on it: table hours, which count only when relaxation is on. · **answered 2026-12-17 by the owner: A.** "Split by yards"
- [x] D3 — Estimate mode places single pieces along a ply; the 100-piece example speaks of 2-piece bites (5 bites × 10
  plies) · options: A) single pieces (built; that order still cuts exactly 100 in one spread) B) add an optional
  pieces-per-bite field · recommended: A · waits on it: nothing. · **answered 2026-12-17 by the owner: A.** "Single pieces"
- [x] D4 — Run flags and warnings, and the seeded settings' labels and notes, come from the backend in English only;
  the page's own text is English and Spanish · options: A) send message keys and translate them on the page, in a
  later pull request B) leave them in English · recommended: A · waits on it: a Spanish reader of flags and settings. · **answered 2026-12-17 by the owner: A, in a later pull request; this build keeps English.** "Translate later" · **done 2026-12-22 (AC27):** the page translates the settings from its locale files; the backend writes its messages in the language the page sends, because the reports need the same Spanish and it already writes the math in the page's language
- [x] D5 — research: the lay plan notes' inputs for sample 2 and for sample 3 Items 1, 4, 5 and 6, so those checks
  can join the build · waits on it: the full sample 3 known-answer check. · **answered 2026-12-17 by the owner: leave them out; the checks cover the complete samples only.** "Yes, leave them out"

## Approval

Approved on 2026-12-16 by the owner's recorded approval of the build. Changes after approval: none to the calculation;
D1 to D5 above were this build's questions for the owner, all answered on 2026-12-17.

The Dec 19 update (see the top of this file) was approved by the owner on 2026-12-19: "Approved, start both". It
adds scenarios S6b and S6c, criteria AC16 to AC21 and the mixed-marker known answer; the calculation reference
below the update is unchanged apart from what `docs/SETTLED.md` records.

Later on 2026-12-19, a hands-on test of the thread calculator found problems its sibling calculators may share. Here
AC18 and AC21 now say exactly what they already asked: the math keeps whole numbers and rounds only what it shows, and
every figure in the workbook is live. No scenario, figure or known answer changed.

The Dec 23 simple first screen (see the top of this file) was approved by the owner on 2026-12-23: "Looks perfect!!!"
on its mock, "Yes, go with these." on its question, inputs and answer, and "Yes, for every role" on who meets it
first; the same day he took the style list out ("there should not been styles listed") and approved the "What you're
cutting" line in its place ("Yes, do that"). It adds scenario S8 and criterion AC31; no calculation, figure or known
answer changed.

The Dec 23 one set of cutting values (see the top of this file) came from the owner's word on 2026-12-23: "Fabric
list? Are your serious?", then "Yes, send the fix" to the plan, and "Keep them apart" on two typed fabric names. It
adds criterion AC32; the calculation is unchanged, and with the shipped values no figure or known answer changed. A
store whose fabric types held different values (the seed's own list put 8 plies on vinyl or upholstery) cuts every
fabric with the one set from then on; the new version's note names each value that differed.

The Dec 23 quick screen's inputs (see the top of this file) came from the owner's word on 2026-12-23: "Perimeter per
piece? No way. Nobody at the shop floor level has this information. Fabric type, yes but never as a list. Again, this
is open and generic." They add the typed fabric name to scenario S8 and criteria AC31 and AC32; no calculation, figure
or known answer changed.

Ratio markers step 2 (see the top of this file) carries out the owner's Dec 19 decisions on the ratio-marker analysis,
whose second step was this search; he started the build on 2026-12-25 and that day picked the quick plan for the
public demo ("Quick plan on demo"). It adds scenario S6d and criterion AC37; the figures of an estimate move only
where the search finds a better plan, and with the shipped values no known answer, golden case or guide example that
already passed moved (the backend test suite on this branch, Dec 25).

The cut details on the quick answer's card (see S8) carry out the owner's pick of 2027-01-01, "Show and edit", from
three options put after the Jan 1 app audit found every quick answer cut with the sample's 120 in of perimeter,
unannounced. The perimeter, panels and drill holes stay off the first screen's inputs, as the Dec 23 word above asks:
they show as one line on the answer card, the sample's until changed, and open on the card only when Change is
pressed. They add to scenario S8, criterion AC31 and *Where data goes*; untouched, no calculation, figure or known
answer changed.
