# Cutting room calculator: settled decisions

Read this before changing or ranking anything. One line per decision: what was decided, why where it matters, and
when. A review finding that conflicts with a line here goes under "Settled", not in the faults. Judge every rule and
spec line by its purpose, not its exact words; when unsure whether something is a rule or a thought, ask the owner.
No private values are kept here. Follows Calculator conventions note v1.4 (`docs/CONVENTIONS.md`). Public copy of the
owner's settled list, updated Dec 19, 2026.

## Shared by the portfolio's calculators

1. Purpose is BOM usage or capacity planning: realistic estimates from good, configurable defaults, not the exact
   truth (Dec 14).
2. Only PowerUser and Admin see or change rates and costs; other settings are read-only to Creator and Reader
   (Dec 14 and 15).
3. Public means logic, minutes and generic names; rates are flat round placeholders; examples are made up or from
   published studies; real values live only in a private check, never in a repository (Dec 16).
4. Public wording is generic: no company or client names. Data that implies a process is fine. The author's name stays
   (Dec 16).
5. MIT licence (Dec 16).
6. Capacity is stated in output units; hours stay visible as the working detail; each reduction is one named setting,
   applied once (Dec 16). Why: no unknowns hidden inside stacked percentages.
7. Hours per week default to the legal maximum for the plan year; a PowerUser can lower it, for example to 40 (Dec 16).
8. Lengths show in yards and inches, with a metric switch (Dec 16).
9. The visual standard's range rule is for repeated-run results, so it does not apply; estimates carry a flag and a
   source tag instead (Dec 16).
10. The guide carries one general note: built on published methods, checked against published studies, defaults are
    starting points. Not a source list, not a source per value (Dec 17).
11. Change notes are kept with each settings version and readable in the saved history; they are not shown on the main
    screens (Dec 17).
12. Accessibility, focus, contrast and wrong numbers are always faults; nothing here settles them.
13. Results show their logic as named formulas with parentheses around every group (redundant ones too), bracketed
    numerators and denominators, and long formulas split into named steps. On screen: plain-word names plus a line
    with the run's numbers plugged in. XLSX export: code-style names with live formulas (Dec 19). Why: a reader should
    never have to remember operator order, and anyone can redo the result by hand. The math carries whole numbers and
    rounds only what it shows; every figure in the workbook, sentences and full tables included, is a formula on its
    Inputs sheet (Dec 19, after the thread calculator's hands-on test).

## Method and values

14. Spreading is fixed minutes per ply plus minutes per yard, both estimates until a short and a long lay are timed
    (Dec 15). Why: start, stop and end cut happen once per ply.
15. Overproduction 3% by default, set per product or material (Dec 15); one site value for every fabric since Dec 23
    (57), and an item may still carry its own.
16. End allowance 2 in per ply by default (one inch at each end), set per fabric (Dec 15); one value for every fabric
    since Dec 23 (57).
17. Rolls are counted per fabric and color group (Dec 15), the fabric being the name typed on the order (Dec 23, 58).
18. Plotter time is its own resource, not crew labor; plotter handling per marker job is charged to the support crew,
    as an estimate. Plotter count is a site setting, 2 per six 30-yd tables by default (Dec 15).
19. Ticketing mode is chosen on the order: per stack by default; per piece adds a small time per piece, as an estimate
    (Dec 15).
20. "Parity" grouping is dropped; grouping is by fabric and color, with an allow-grouping flag per product
    (Dec 15); the fabric is the name typed on the order, and two names never share a spread (Dec 23, 58).
21. Two input modes from the start: known markers, and estimate mode for quotes (Dec 16). Estimate mode handles single
    pieces (Dec 16).
22. Marker making and relaxation are optional and off by default; relaxation occupies table capacity, it is not labor
    (Dec 16). Why: the bottleneck can be the tables, not the cutters.
23. Roll loading is split by yards (Dec 16).
24. Test samples with missing data are left out, never filled with invented inputs (Dec 16).
25. The calculator is judged by fabric per unit; within about 5% of published examples is fine (Dec 17).
26. The lay plan may cut a fairly good approximation of the order quantity, close to it within a tolerance, rather
    than an exact count; both over and under happen, driven by the marker (Dec 16).
27. An order that gives more spreads when extra pieces are allowed (for example 7 instead of 6) is expected, not a
    fault (Dec 17).

## Ratio markers, step 1 (Dec 19)

28. The marker list follows the cutting room's own request columns: style, size, sets, copies, color and plies.
29. Mixed markers (several sizes on one marker) are entered in known-markers mode by giving lines of one fabric and
    color the same marker name; one of them gives the length. The marker repeats as often as its most demanding size
    needs.
30. Keep a style family together is a preference, on by default: in estimate mode a spread carries one style while
    the plan allows it.
31. Maximum plies were set per fabric type, 32 for fabric and 8 for vinyl or upholstery by default, from 1 up to 500;
    since Dec 23 they are one value for every fabric, 32 by default, from 1 up to 500 (57). Estimate mode prefers 16 plies or more where the spreads allow it (a soft floor, a site setting).
32. A splice allowance (per fabric until Dec 23, one site value since, 57) is optional and off by default; when on, each roll joint on a known marker costs one
    marker's pieces, with the rolls counted on the lay length, as the fabric rolls are (Dec 19 review).
33. The published sample keeps its own 40 plies while it is unchanged; any edit makes the order the person's own.
34. Step 2, a joint solver that picks the size ratios itself, was not part of this step; it came on Dec 25 (62).

## The page

35. A lay longer than the table does not stop the run: the number shows, labeled "if the lays fit", with the cause
    beside it, and there is no "Exact" chip (Dec 18). The spec's "run stops" line is about a piece that cannot fit,
    not a lay.
36. The headline is cutting hours first, shifts second; days are not shown (Dec 18). Why: a cut ticket is good for so
    many hours; days read as sewing days.
37. An empty order shows the placeholder "Enter an order to see cutting hours" (Dec 18).
38. A slim lead at the top; on wide screens the order sits beside the answer (Dec 18).
39. Removing a line shows a 5-second undo note, not a confirm dialog (Dec 18).
40. The sample order is a published sweatshirt case, with the on-page note "Based on a published case study from a
    European textile journal, and checked against other published examples." Its source is kept privately and left
    off the page on purpose (Dec 18).
41. The first visit opens with the sample loaded and a banner; the first edited value makes it the person's own data.
    A returning visit shows the last order (Dec 18).
42. Guide mode is on for new users, with a clear off switch; it shows the next field inline. The guide is written for
    PowerUser and Admin and shows that every value can be changed (Dec 18).
43. The approved mock's look is the base, with Tabler icons; motion is 80 to 150 ms for small changes and at most
    250 ms for large ones, with an in-app switch that starts from the device's reduce-motion setting (Dec 17 and 18).
44. Backend messages and settings are translated in a later pull request (Dec 16). Done Dec 22 (SPEC AC27): the page
    shows the settings' labels, notes and units from its own locale files; the backend writes every message, flag,
    warning and version note in the language the page sends, because the reports need the same Spanish and the
    backend already writes the math in the page's language. Names a person typed
    (fabrics, site profiles, the order's own text) stay as typed.
45. The cutting crew is fixed: a big order means longer hours, not more people. The calculator never suggests a
    different crew size; past the horizon the page says how much longer the order takes, in hours and extra shifts
    (Dec 19). The planning horizon is 1 to 5 shifts.
46. A support crew apart from the cutting crew, default 1 person (Dec 22). The cutting crew spreads, loads rolls and
    cuts; the support crew bundles, numbers, racks and tickets the stacks, handles the plotter and makes new markers.
    Cutting hours come from whichever of the two crews, the plotters or the tables runs out first; a support crew of 0
    puts all the work on the cutting crew. Why: in the owner's Dec 20 test, a room with two cutters and one support
    person either had the support work charged to the cutters or, with the support person added to the crew, got an
    answer that was too short. Roll loading stays with the cutting crew, who load each roll at the table.

## Settled Dec 23 (the owner's yes to fix the older-data and translation review)

47. One section order everywhere (Dec 23): the shift (hours and capacity) > fabric > markers (the marker list, then
    its lay plan) > people > cost, on the page, in the report body, the full tables of the PDF, XLSX and CSV, and the
    guide (EN and ES); settings and notes stay at the end.
48. A store an older version wrote reads in today's shape and wording, no stored value changed and no fabric type,
    profile or site added or removed (since Dec 23 its fabric types fold once into one set, 59); a saved result missing a part opens as an earlier version's result, numbers as
    saved. Flags, warnings and version notes are kept as codes and written in the reader's language; the seed's own
    names read in Spanish on the Spanish page and reports, and names a person typed stay as typed.
    A shipped name stays in English where a person gave another of the same list its Spanish name, in every place a
    view names it (tables, flags, warnings, version notes, the saved results' list). The sample order's own words
    read in Spanish on a run of the sample, while the request and the store keep the English.
49. Every number the backend shows rounds half up on its decimal value, as the page and the workbook do (22.985 reads
    22.99), through `backend/app/engine/rounding.py`; a figure shown to fixed places (the CSV, the appendix, the
    headings) keeps its trailing zeros. A guardian test fails on Python's round() or a format precision in a display
    path. The math's cutting hours step ends on the hours as the answer shows them, to one decimal. Two parts shown
    beside their total add up to it as shown (Dec 23, the owner's Mac sweep): the crews' hours (tiles, meters, the
    answer's line, the hours chart, the capacity table, the people section), and the labor and the marker paper on the
    cost tile and the cost line (PDF and XLSX). The minutes table's labor total reads the cost line's labor, so the
    page shows one labor figure; its activity rows are each rounded alone and can miss that total by a hundredth. The
    cost table (PDF appendix, XLSX, CSV) and the cost chart show the activities and the marker paper, each rounded
    alone, as before.

## Settled Dec 23 (the owner's Mac recheck and his footer feedback)

50. Display only (the figures check of pull request 12 compared main and this branch: 0 of 1,767,490 values differ): a
    blank-named order reads "Orden sin nombre" in Spanish wherever it is named, the sample's run included; a year takes
    no thousands separator; the Spanish roles are Lector, Creador, Usuario avanzado and Administrador, the embroidery
    calculator's words; the section showing the markers first is "Marker list and lay plan". The footer is "Made by
    Manuel Campos for the manufacturing industry" on the page and beside the PDF's page number; the PDF footer leaves
    out the app's name, which stays on the cover, because the longer line with the name ran past its half of the footer.
    The font and icon licences are in the README's credits.

## Settled Dec 23 (the simple first screen)

51. The app opens on one floor question, "How long will this order take to cut?", for every role and the demo, as its
    own tab; the full planner is unchanged, one tab away and at the end of "See how it's figured" (the owner: "Looks
    perfect!!!" on the mock, "Yes, go with these." on its question, inputs and answer, "Yes, for every role").
52. A color's sizes add up into the order's one marker: one line per color, its pieces the sum of its sizes (the owner:
    "Add them up").
53. The due date is quick buttons, Today, Tomorrow and In 3, 4 or 5 days, one cutting shift a day: the planning horizon
    of 1 to 5 shifts (the owner: "Quick buttons").
54. The simple screen sends the full planner's own request for the same order to the same live answer, so its figures
    are the planner's; it shows hours first and shifts second (16), the spreads and plies and the fabric with its rolls
    beside them, and the pieces to cut; past the due date it names more shifts with the same crew and the extra hours,
    or a later date, never a bigger crew (25).
55. No styles are listed on the simple screen: the app is generic, for whatever silhouettes the person plans to cut
    (the owner: "there should not been styles listed. The app is generic and adaptable to whatever the user is
    planning to cut"). A short "What you're cutting" line ("Lo que va a cortar") holds only what the marker math needs,
    the marker length (yd, or m under the metric switch) and the garments per marker, filled in from the sample's
    marker and editable right there (the owner: "Yes, do that"); both go on every color's line, the rest of the line
    comes from the sample's, and an order of one's own sends the generic item word "Garment" ("Prenda") and no product.
    Since Dec 23 the line also takes the fabric's name, typed (60).
56. The simple screen keeps 41 too: a returning visit shows the last order the person left on this browser, kept in
    the browser's own storage per person, as the embroidery calculator's quick answer does; a first visit opens on the
    sample (the separate review, Dec 23, quoting 41).

## Settled Dec 23 (one set of cutting values)

57. No fabric list (the owner, on the list the settings carried: "Fabric list? Are your serious?", and "Yes, send the
    fix" to the plan). The calculators are open and generic, for any shop, so they carry no list of fabrics: Settings
    hold one set of cutting values for every fabric (maximum plies, roll length, cuttable width, end allowance,
    relaxation time, splice allowance, overproduction tolerance) with the values they shipped with. The fabric is a
    name typed on the order, a label on the order and every export, which selects no value. The label stays as
    typed in every language and export; only the untouched sample's Body (Cuerpo) and a run saved before Dec 23, cut
    on the site's fabric types, read their fabric names in the page's language (the separate review, Dec 23). Run
    again on such a run brings its one-run changes by fabric type back on the one set, with a note that they now
    cover every line; two that give one setting different values are sent as kept, so the backend refuses them, until
    the person sets that setting.
58. Two typed fabric names stay apart (the owner: "Keep them apart"): they never share a spread and each gets its own
    roll count. Names are compared exactly as typed (case kept, ends trimmed), the same way colors are, so "Denim" and
    "denim" are two groups.
59. A store saved with fabric types folds once, at start or when a version saved with them is first read, into a new
    settings version: the values of Body, the sample's fabric and the seed's first, else of the first in its list, so
    an order cut on it works out as before; its note names every value another fabric type held that differed (the
    seed's list held 8 plies for vinyl or upholstery), and a change the fabric type's own tolerance made to the site's. A result saved before keeps its fabric types' values and shows
    what it used.

## Settled Dec 23 (the quick screen's inputs)

60. The quick screen asks only what the floor reads from the order (the owner: "Perimeter per piece? No way. Nobody
    at the shop floor level has this information. Fabric type, yes but never as a list. Again, this is open and
    generic."): the pieces per color (a total or by size), the marker length, the garments per marker, the due date and
    the fabric's name, typed in a plain Fabric ("Tela") field on the "What you're cutting" line, with no list or
    suggestions. The perimeter per piece, drill holes and panels stay the sample line's, as defaults. The name goes on
    every color's line, into the full planner's fabric field and on every export, and is kept with the last order; it
    is a label and never changes a figure (57). While the sample is untouched the field shows Body (Cuerpo) and the
    request carries Body; editing it makes the order one's own and Bring the sample back restores it; a blank name gets
    the planner's own check and word. An order kept before this reads with the sample's fabric word.

## Settled Dec 23 (the public demo)

61. One switch, `CRC_DEMO=1`, makes the hosted public demo (SPEC AC36): no shared setting or site profile saved
    and a visitor's runs kept only as long as the host's disk ("It doesn't matter if these do not save data"), each
    browser its own anonymous visitor with its own runs and exports, every visitor a PowerUser,
    shared settings never saved ("Own run only, otherwise it would be very confusing for each user"), no sign-in,
    accounts or team mode, and the line "Public demo: nothing is kept. Run and export as many times as you like." on
    every screen. With the switch off the app is unchanged; no figure changes either way.

## Settled Dec 25 (ratio markers, step 2)

62. In estimate mode a joint ply-height search plans the ply heights of every line of a fabric and color group
    together (SPEC AC37), on the owner's Dec 19 decisions: ply heights come from the calculation, the maximum plies
    the only cap, the preferred lowest ply height a preference; keep a style family together a preference, on by
    default; up to 30 s, the quick plan shown at once and replaced when the search is done. Its plan replaces the
    quick plan only when it has fewer spreads, fewer pieces over or fewer spreads under the floor, in that order, so
    no figure moves otherwise. It runs HiGHS (MIT licence) on the machine, bounded by node counts, so on the same machine
    the same order gives the same plan whenever it finishes inside the order's one 30 s cap. The public demo shows the quick plan only, with a line that the search can give a
    better plan on your own computer (the owner, Dec 25: "Quick plan on demo").

## Settled Dec 31 (the capacity answer in the hand-off file)

63. The hand-off file carries the capacity answer the page shows, in one optional `capacity` block copied from the
    saved result: pieces and plies a week, pieces an hour, the hours a week used, the resource that limits the order
    and the efficiency setting used; no rate or cost (the owner: "Yes, that is fine."). It makes the file format
    version 2 and the conventions note v1.4. Once a core app reads it, the core app takes precedence and may answer
    differently with variables of its own; that does not make the calculator wrong (the owner: "That doesn't make the
    calculator as incorrect or defective, and must be clear on that."). The calculators stay optional add-ons.
