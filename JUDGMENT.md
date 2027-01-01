# Judgment log

What reviews changed (CLAUDE.md, *Judgment log*).

- **2026-12-17 — Both tie-breaks find the fewest spreads; option labels say what they do** (pull request 1)
  - Produced: the estimate-mode group search climbed from one starting plan, and the run choice was labelled "Fewest spreads" or "Shortest lays".
  - Wrong: on a published five-size order, "Fewest spreads" stopped at 4 spreads while "Shortest lays" found 3, with the same fabric per piece. Both choices rank spreads first, so the label promised what the search did not deliver; and the choice only breaks ties, which neither label said.
  - Caught by: a test against published cut-order studies, run before the owner's own test.
  - Decision: "Wording plus search fix (your pick): the app then finds the fewest spreads it promises, and the checks get rerun."

- **2026-12-19 — Four fixes from the owner's test of the page** (pull request 1)
  - Produced: Run again rebuilt the order without its one-run changes; the planning horizon took 0; the read-only
    settings list rounded each value to two decimals; the guide printed its worked example's fabric as 644.40.
  - Wrong: a rerun gave a different answer from the run it repeated; a horizon of 0 shifts has no meaning; 0.3627 min
    per ply showed as 0.36, which a reader would take as the setting; the page showed 644.44 for the same fabric.
  - Caught by: the owner, testing the page on Dec 17.
  - Decision: "Approved, start both" (the owner's go-ahead on Dec 19 for the rebuild that carries the four fixes, each
    now with its test: `test_api.py` for the first three on the backend, `units-format.test.ts` for the exact value on
    the page, and `test_guide.py`, which reads every number in the guide from its own text and checks it against the
    app).

- **2026-12-19 — Eight fixes from the separate review of the rebuild** (pull request 1)
  - Produced: the rebuilt page and engine, with CI green.
  - Wrong: results saved before the rebuild failed to open; an old horizon key outranked the stepper; rows were
    numbered among the lines sent, not as the page numbers them, and a shared-marker line could reach the backend
    without its length; in metric the math showed lengths in yards beside a page in meters; the page worked out the
    hours past the horizon apart from the exports; splice rolls were counted on the marker length while the rolls
    shown count the lay length; the sample's 40-ply gate had no test; and the new tests were not shown failing first.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent, as CLAUDE.md asks for review findings: each fixed with a test that fails on the
    old code, and the checks rerun.

- **2026-12-19 — Eight fixes carried over from the thread calculator's hands-on test** (pull request 1)
  - Produced: the rebuilt calculator, its reports and its page, with CI green.
  - Wrong: the workbook typed in most of its figures (sentences, conditions, tiles, full tables) and stored the lay
    plan's and fabric's answers as text, so a changed input left them stale; the math chained rounded figures, so a
    figure could land 0.01 off the table beside it; Save saved again on a second press, and the settings Save made a
    version with nothing changed; at 390 px the settings and accounts tables ran off the screen with nothing to say
    so; "See the math" stopped with its heading under the slim answer bar; the reports printed UTC times with no
    zone; a flag could print a setting's float noise; the page named solo mode and the seed as "solo" and "seed".
  - Caught by: the coordinator, from a hands-on test of the thread calculator that found the same problems there.
  - Decision: settled by the agent, as CLAUDE.md asks for review findings: each fixed with a test that fails on the
    old code (`test_xlsx_live.py` changes an input and holds every sheet to the run with that input, cell by cell;
    `test_mathview.py` holds each formula to the engine's own figure), and the checks rerun.

- **2026-12-22 — The support crew holds at 0 in the workbook, and the story names both crews** (pull request 5)
  - Produced: the support crew split, with the math view building the support crew's lines only when the run had a
    support crew, a guide story that gave both crews' minutes as one total, and public text that sourced the support
    crew's default to a real room.
  - Wrong: in a workbook from a run with a support crew, a support crew of 0 on the Inputs sheet divided by zero and
    broke every figure after it; the story's total did not divide into the hours it said it gave; the source line
    pointed at a real room's staffing; a run saved before the split listed its support crew of 0 as the default.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent, as CLAUDE.md asks for review findings: the math keeps a test on the support crew in
    its formulas (`test_xlsx_live.py` sets it to 0 and back), the story names each crew (`flow-story.test.ts`), the
    source reads as the owner's estimate, a saved run marks the value "before this setting", and the checks rerun.

- **2026-12-22 — The hand-off stays English, the product reaches the PDF's heading line, and crew hours come from one figure** (pull request 6)
  - Produced: the calculator's face: Spanish throughout, the product on every export, and the cutting room's order
    with a new people section.
  - Wrong: the JSON hand-off exported from the Spanish page carried its flags in Spanish, though another app reads it
    in English; the product the spec promised on each PDF section's heading line was missing there; the page's crew
    hours tile and the reports' people answer each added the two crews' hours on their own, with no guide formula;
    the Spanish named the relaxation setting two ways; per-piece ticketing time was left out of the conditions it
    changes; a test used a person's first name.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent, as CLAUDE.md asks for review findings: the hand-off is exported from the
    untranslated view (`test_words.py` compares both languages), the heading line carries the product
    (`test_product.py`), the engine gives one `work_hours` figure that the tile, the reports and a new math line read,
    with its worked example in the guide (`test_guide.py`), "reposo" everywhere, the ticketing condition added
    (`test_face.py`), and the checks rerun. Translating messages in the backend in the page's language rather than
    by keys on the page (D4's option A) is the agent's call: the reports need the same Spanish, and the backend
    already writes the math in the page's language.

- **2026-12-22 — The crew hours tile's parts add up to its total** (pull request 6)
  - Produced: the crew hours tile and the reports' people section, each crew's hours rounded on its own.
  - Wrong: the tile read 6.99 h with its parts at 6.49 + 0.49 = 6.98, so a reader adding them saw a gap.
  - Caught by: the owner's Mac check.
  - Decision: "Fix rounding, then merge". The parts are shown so they add up to the total as shown (the part whose
    rounding moved it furthest the other way takes the missing hundredth), on the page, in the PDF and in the
    workbook's formulas; no calculated figure changes. Tests: `test_face.py` (report and workbook) and
    `shown-parts.test.ts` (page), on the same cases.

- **2026-12-22 — A private check's values show only in the owner's own terminal** (pull request 7)
  - Produced: a private check FAIL line that printed the expected value, the app's value and their difference.
  - Wrong: it printed them wherever the output went, so a check run by an agent, piped or logged would have carried
    private values into a transcript or a log; the comment's "never written to a file" said more than the code made
    true; and six significant digits could hide a cent.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent, as CLAUDE.md asks for review findings: the values print only when the output is a
    terminal, and otherwise the line says they are hidden (`test_private_check_script.py` tests both); the comment
    says what the script does; the values print in full.

- **2026-12-23 — Spanish fabric names: a typed "Cuerpo" and a pasted one** (pull request 8)
  - Produced: the Spanish page and reports read the seed's fabric types in Spanish (Body as Cuerpo), and paste matched
    a fabric type by its stored name only.
  - Wrong: a fabric type someone named "Cuerpo" beside the shipped Body read the same as Body, so a report's
    conditions and named cells could stand one fabric for the other; and rows copied from a Spanish export, which say
    Cuerpo, were refused as not in the list.
  - Caught by: the separate review pass.
  - Decision: settled by the agent: a shipped name stays in English where its Spanish name is taken in the same list,
    and paste takes either name and keeps the stored one; both are display only and no figure changes.

- **2026-12-23 — A shipped name kept apart from a person's own in the flags, notes and saved list too** (pull request 8)
  - Produced: the fix above, applied to the settings, changes and tables of a run's view.
  - Wrong: the flags and warnings, a settings version's note and the saved results' list still named the shipped
    Body "Cuerpo" beside a person's own "Cuerpo" (and Site A "Planta A" beside a person's "Planta A"), while the
    commit and a docstring said one name never stands for two fabrics.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: every place that names a shipped fabric or profile passes the list it belongs to
    (`test_names_taken.py`); the docstring names the places it covers.

- **2026-12-23 — Every number the backend shows rounds half up, with a guardian** (pull request 8)
  - Produced: half-up rounding in the math view, the CSV and the appendix, with a claim that every shown number
    rounded half up.
  - Wrong: the reports' settings table, the PDF's chart labels, a chart caption and several messages still rounded
    with an f-string's precision, half to even on the float, so the claim was not true; and three copies of the
    half-up helper.
  - Caught by: the reviewer agent and the publication check.
  - Decision: settled by the agent: one helper (`app/engine/rounding.py`) for every display path, and a guardian
    (`tests/guardians/test_shown_numbers_round_half_up.py`) that fails on `round()` or a format precision in a
    display path, with its exceptions named; no figure changes.

- **2026-12-23 — The sample's words go to the backend in English** (pull request 8)
  - Produced: the Spanish page loaded the sample as "Sudadera / Jaspeado" and sent those words.
  - Wrong: a saved run of the sample stored Spanish words, which then showed on English pages, in English reports
    and in the hand-off file.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the request and the store keep the English; the page and the Spanish reports
    show the sample's own words in Spanish on a run of the sample only (`sample-words.test.ts`, `test_api.py`).

- **2026-12-23 — The saved result's chip, the meters and the guide note get behaviour tests** (pull request 8)
  - Produced: the one-run chip's words, the meters' crew hours and the "Try it" note, checked by an end-to-end test
    that passed on `main` too.
  - Wrong: nothing showed the new behaviour failing on the old code; and the "Try it" note showed when the only
    difference was the maximum plies the example sets for its own run.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: unit tests on the real components (`saved-result.test.ts`) and on the note's rule
    (`guide-differs.test.ts`), shown failing on `main`; the note leaves out what the run sets itself.

- **2026-12-23 — The math's cutting hours end on the answer's value** (pull request 8)
  - Produced: the math view's cutting hours to two decimals (4.52 h) while the answer and the reports show one (4.5).
  - Wrong: the step's last line and heading did not match the answer.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the two-place line stays (the guide's checked example uses it) and a last line,
    the hours as the answer shows them, ends the step; the heading shows one decimal.

- **2026-12-23 — The cost line and every copy of the crews' hours add up as shown** (pull request 11)
  - Produced: the cost line's labor and marker paper each rounded alone, and the answer's "Set by the cutting crew"
    line reading the crew's hours rounded alone, while the tiles showed the parts that add up.
  - Wrong: a large order's cost line missed its total by a hundredth, and the answer said 6.49 h beside a tile of
    6.50.
  - Caught by: the owner's sweep on his Mac.
  - Decision: the owner's: "Please address all findings and fix as needed". The labor and marker paper take the
    crews' rule (`cost_parts`, `costParts`); the answer's line reads the crews' parts (`crewParts`). No figure changed.

- **2026-12-23 — The cost table and its chart keep each row rounded alone** (pull request 11)
  - Produced: the cost table's and the cost chart's marker paper moved by a hundredth to fit the cost line's labor,
    and the records said the cost table, the chart and the minutes table add up.
  - Wrong: neither shows the labor, so the moved marker paper could make rows that added up miss by a hundredth; the
    activity rows are each rounded alone, so the claim did not hold.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the cost table and the chart show the marker paper rounded alone again; the
    cost tile and the cost line add up, the minutes table's labor total reads the cost line's labor, and SPEC AC29
    and `docs/SETTLED.md` 49 say so.

- **2026-12-23 — The sample's blank name reads in the page's language too** (pull request 12)
  - Produced: the Spanish view named a blank order "Orden sin nombre", then the sample's own-words step wrote the
    stored name back over it, so a sample saved with a blank name read "Untitled order" on the Spanish heading,
    reports and download names while the saved list said "Orden sin nombre".
  - Wrong: one name for one order on the list and another on the result it opens.
  - Caught by: the owner's recheck on his Mac.
  - Decision: the owner's recheck list asked that a blank-named order read "Orden sin nombre" everywhere in Spanish;
    the sample's name now takes the blank-name rule after its own words (`words.localize`). No figure changed.

- **2026-12-23 — The simple screen lists no styles; it asks what is being cut** (pull request 13)
  - Produced: a style line ("Style: … · its marker comes from engineering") with a Change style picker listing the
    sample's style and each saved order's marker.
  - Wrong: the app is generic; a style is whatever silhouette the person plans to cut, so a list of styles has no
    place on it.
  - Caught by: the owner, reviewing the pull request.
  - Decision: the owner's: "there should not been styles listed. The app is generic and adaptable to whatever the
    user is planning to cut", then "Yes, do that" to a "What you're cutting" line with only the marker length and
    garments per marker, filled in from the sample's marker and editable there. No figure changed.

- **2026-12-23 — The simple screen's review findings** (pull request 13)
  - Produced: a quick answer that sent a typed marker length exactly as typed while the planner it opens rounds the
    length to 6 decimals; an order lost on every visit; no message when the server could not be reached; line
    messages not tied to their fields; "renglón" where the app says "línea"; a guide section past 150 words.
  - Wrong: a marker typed with more than 6 decimals was not the same order in the planner, and the 600-order check
    typed the marker into the planner again, so it could not see it; settled 41 asks that a returning visit show the
    last order; the screen stayed blank on a failed start.
  - Caught by: the separate review.
  - Decision: settled by the agent: the simple screen reads the marker as the planner's field holds it, and the check's
    planner side is the form the planner opens with; the last order is kept in this browser per person; the start
    shows the app's load message; each message is tied to its field and each field names its line. No figure changed.

- **2026-12-23 — No fabric list: one set of cutting values, the fabric a typed name** (pull request 14)
  - Produced: Settings carried a list of fabric types (Body, Main, Lining, Vinyl or upholstery), each with its own
    maximum plies, roll length, width, end allowance, tolerance, relaxation and splice allowance, and the planner's
    fabric was a pick from that list, which chose the values a line was cut with.
  - Wrong: the calculators are open and generic, for any shop (apparel, upholstery, automotive seating); a built-in
    list of fabrics breaks that, and a shop floor names its own fabrics.
  - Caught by: the owner: "Fabric list? Are your serious?"
  - Decision: the owner's "Yes, send the fix" to the plan, and "Keep them apart" on two typed names: one set of
    cutting values among the site's settings, with the values they shipped with; the fabric a typed name that labels
    and groups the lines; a store with fabric types folds once into Body's values, else the first's, and its runs keep
    what they used. No figure changed for the shipped values (the figures check in the pull request).

- **2026-12-23 — The quick screen asks the fabric's name, typed** (pull request 14)
  - Produced: a quick screen whose fabric was the sample's, fixed, with no field for the order's own fabric.
  - Wrong: the fabric is a name the floor reads from the order, so the screen gave no place for it; a perimeter per
    piece is not known on the floor, and a list of fabrics breaks an open, generic calculator.
  - Caught by: the owner: "Perimeter per piece? No way. Nobody at the shop floor level has this information. Fabric
    type, yes but never as a list. Again, this is open and generic."
  - Decision: the owner's inputs: pieces per color, marker length, pieces per marker, due date and the fabric's name,
    typed. A plain Fabric field on the "What you're cutting" line, the sample's Body while untouched; the name goes on
    every line, into the planner and the exports, and changes no figure.

- **2026-12-23 — A typed fabric stays as typed; Run again keeps an older run's clash; the fold names the tolerance**
  (pull request 14)
  - Produced: the Spanish page and the Spanish exports read a typed "Lining" as "Forro" and a typed "Body" as
    "Cuerpo"; Run again flattened an older run's one-run changes by fabric type into the one set, the last fabric
    winning; the fold note left out the site's tolerance when the fabric type it came from had its own.
  - Wrong: a fabric is a label as typed (settled 44, 57); two fabric types that disagree were to be refused (AC32),
    and the page picked one in silence; a settings version changed a value its note did not name.
  - Caught by: the reviewer agent (the separate review).
  - Decision: settled by the agent: a fabric's name reads in the page's language only on the untouched sample and on
    a run saved before Dec 23; Run again sends a clash as kept, so the backend refuses it with its own message until
    the person sets that setting, and a change that agrees comes back on the one set with a note that it now covers
    every line; the fold note names a change to the site's tolerance. No figure changed.

- **2026-12-24 — The full planner, Saved results, Settings and the shared header fit a 360 px phone; Spanish says
  "orden" and names the PowerUser** (pull request 15)
  - Produced: at 360 px, tabs 26 px tall and header buttons 36 to 42 px; text of 11 to 13 px in the planner (tags,
    units, ticks, table headers, step numbers), the saved list's headers, the sideways hint and the toast; Settings'
    number boxes squeezed to 22 to 36 px wide by a four-column row; the app's title cut off; the plies on a lay-plan
    bar white on gray at 3.8:1. At every width, an order field's label and its spoken name glued the unit to the name
    ("Marker lengthyd"). In Spanish, the cost tile's tag read "PowerUser", and the page said "orden" in most
    places but "pedido" in the plan tab, the saved list's column and the overproduction switch.
  - Wrong: tap targets under 44 px, text under 14 px, values that could not be read and a label under WCAG's 4.5:1;
    English and two words for one thing on the Spanish page.
  - Caught by: the owner's final sweep on his Mac (Dec 23); the glued unit by the review of pull request 15.
  - Decision: the owner's: "Yes, send the fixes". At phone width every control is at least 44 px and no text under
    14 px; a Settings row stacks its name, its box and unit, then its source; the title wraps; the bar's plies sit on
    a card-colored label. Wider screens keep their sizes (the Accounts switch's 44 px label too). The unit in an order
    field's label has its space back at every width, a plain bug: Vue drops a space written before a tag at the start
    of a block, so the space is now in the expression. The tag uses the Spanish role name, and those three places and
    the guide say "orden", the word of the quick screen's approved question (`locales.test.ts` finds no "pedido" in the
    Spanish locale file or guide).
    A browser test opens each tab at 360 px in both languages and measures the header, the tabs and the open tab
    (`phone.spec.ts`). No figure changed.

- **2026-12-24 — The plies label reads at every width; a tile's unit and a setting's mark keep their space**
  (pull request 16)
  - Produced: pull request 15 put the plies on a lay-plan bar on a card-colored label at phone width only, so at
    1280 px they still read white on the bar's gray, 3.81:1 light and 4.03:1 dark; and it gave an order field's unit
    its space back, while the same pattern stayed in a tile's value and unit ("100.0yd") and in a setting's name and
    its mark ("Spreading speedEstimated").
  - Wrong: text under WCAG's 4.5:1 on wider screens; two words glued together on the full planner and in saved
    results.
  - Caught by: the review of pull request 15.
  - Decision: the owner's: "Fix all three". The label's rule moved out of the phone-width block, so it holds at every
    width (17.43:1 light, 14.56:1 dark), and `phone.spec.ts` measures it at 1280 px in both themes. The tile writes the
    space inside its unit's expression, as the order field does; the setting writes it as an expression before the
    mark, so the mark's own text stays as it was. A scan of every `.vue` file under `frontend/src` found no other
    space typed on one line where Vue drops it, and the guardian `typed-space-is-kept.test.ts` keeps it so. No figure
    changed.

- **2026-12-24 — "See the math for every step" is a 44 px tap area at phone width** (pull request 17)
  - Produced: at 360 px, the full planner's link under the Flow heading, "See the math for every step" ("Ver el
    cálculo de cada paso"), stood after the lead's sentence about 20 px tall, its line's height. `phone.spec.ts`
    skipped it: its allowance for a link inside a sentence took any link in a paragraph with more text than the link.
  - Wrong: a tap target under 44 px, and a test whose allowance hid it.
  - Caught by: the owner's recheck at 360 px on his Mac (Dec 23).
  - Decision: the owner's: "Fix all five". At phone width the link is a flex box of at least 44 px, as wide as its
    words; wider screens keep its line. The allowance now covers a link only when words of its sentence run on before
    or after it, so a link after a finished sentence is measured; the test alone failed on `main`'s code first. The
    answer card's "See the math" button was already 44 px at phone width; the quick screen shows neither. No figure
    changed.

- **2026-12-24 — The user guide covers every part of the app, in English and Spanish** (pull request 18)
  - Produced: the guide explained the math well but left out most of the screens' controls: Saved results, Settings
    editing, Accounts and sign-in, the app bar, the planner's buttons and run choices, paste, the one-run changes, the
    answer's meters, tiles and tables, and the Guide tab's own Try it. Seven lines were wrong: it said it was for
    PowerUser and Admin only (every role sees it); that a first visit opens the sample in Plan an order (the app opens
    on Quick answer, and the planner opens the last saved order); that clearing shows Undo (it asks first); "panels
    per piece" (the label is Panels); "prefers 16 plies" as a fixed rule (it is the editable Preferred lowest ply
    height, a preference); and two formulas without named variables and brackets.
  - Wrong: of 135 items inventoried from the code, 27 were covered, 33 partly, 68 missing and 7 wrong; a reader could
    not learn from the guide what most controls do, who may use them, or why a value is refused.
  - Caught by: the owner's ask (Dec 24) that each guide "properly reflect each and every portion of the app", and to
    triple-check it.
  - Decision: the owner's ask. Both guides now have a section for every tab and part of the screen, with the
    on-screen names in bold as the page shows them in each language (the guide now renders **bold** and *italics*;
    `guide-coverage.test.ts` checks it), the limits and refusal reasons the code has, and the formulas written with
    named variables and brackets. The three worked examples and the quick example are unchanged, character for
    character. A new guard, `guide-coverage.test.ts`, fails when a tab App.vue shows has no heading naming it in either
    language, when a role goes unnamed, or when the two languages' blocks differ; it was seen failing on a guide with
    the Accounts heading renamed. No figure changed; the review below changed one line of app text.
  - Review (Dec 24, a separate code-against-guide pass of 141 items, 3 with nothing to cover): it found 121 covered, 8
    partly, 7 missing and 2 wrong, and one wrong line of app text. Wrong: the Spanish paste header examples were the
    English aliases (the Spanish page matches only the Spanish words, `es.json` `cut.paste`: estilo, piezas,
    perímetro), and "Run again" was said to keep the one-run changes for every Creator and up (`PlanScreen.vue`
    `oneRun()` sends them only for a PowerUser or Admin). Missing or partly: the quick answer's field messages, its
    "at least" and long-lay labels, its refusal, pace line and load failure; the planner's name, product and
    description limits (120, 120, 240, one line); the tiles and tables waiting on an incomplete line; the Undo note
    that closes at the next edit; paste cells past the last field; the lay plan's "from the marker" chip and foot line;
    the empty saved list; the settings refusals for a blank or unreadable value and hours per week of 0; the quick
    example's lack of Try it. The quick answer's "What it uses" note named a role the app does not have and said the
    settings are set in the planner: it now says the item's values come from the sample's line and the rest are the
    site's settings, set in Settings by a PowerUser or Admin. All 138 are covered now in both languages. The guide also
    says that Plan an order keeps the order only while you stay on its tab, so save first; that loss is a known app
    defect whose fix waits for the owner. The guard now needs the tab's name in bold in the section its heading names
    (it passed before on "Who this guide is for" for the Guide tab) and checks that every bold name is text the page
    shows; it was seen failing on both. No figure changed; the examples are unchanged.

- **2026-12-24 — Plan an order keeps the order being typed while you move between tabs** (pull request 19)
  - Produced: Plan an order held the whole order inside its screen, and a tab's panel is taken off the page while
    another tab shows (reka-ui's TabsRoot `unmountOnHide`, on by default), so coming back reloaded the last saved
    inputs or the sample; the guide told the person to save first.
  - Wrong: unsaved work was lost on a tab switch, with no question and no Undo, though the quick answer already kept
    its order outside its screen for the same reason.
  - Caught by: the guide review of Dec 24 above, which named it as a known defect waiting for the owner.
  - Decision: "keep the order and proceed" (the owner, Dec 24). The order now lives in `lib/planKept.ts`, outside the
    screen, in the page's memory only, for one person (solo, or the name signed in, the key the quick answer uses);
    the screen reads profiles and settings fresh each time it opens. Panels are not kept on the page instead
    (`:unmount-on-hide="false"`), because Saved results, Settings and Accounts would then show what they read when
    first opened. The quick answer also keeps its order in this browser's storage for a returning visit (AC31); that
    is not carried over: the planner's returning visit is the last saved order, and a sign-out drops the kept order,
    so a reload starts as before. Save keeps the order as it is; Clear still asks first; a fill (Try it, Run again,
    Open the full planner) replaces it as it replaces the order on the screen. The browser test was pushed alone first
    and failed in CI on main's code (`plan-kept.spec.ts`), coming back on the sample's Sweatshirt; its very first run
    also caught a mistake in the test (it pressed Shorter lays, which only Estimate markers shows), fixed and rerun
    before the fix went in. `plan-kept.test.ts` checks the store and the screen opened again. No figure changed.
  - The separate review's five findings, fixed in one commit. The Undo note is the page's, but its Undo restores the
    planner, so an Undo pressed after leaving the tab restored nothing: the planner now closes the note it showed,
    without undoing, when it leaves the page (another screen's note stays). A kept sample came back in the language it
    was kept in: it now reads the sample's words in the page's language, as Load sample order does. AC34 said a fill wins over the kept order, with no test
    of it; a unit test now checks it. Save after a tab
    trip read Save result again and a second press saved a copy: the kept order now carries the saved result and the
    settings version it was figured on, and comes back Saved only while the order is unedited and the profile's
    settings version is the same (a change in Settings while away makes a new version, so the answer is no longer the
    saved one). AC34 named the button "Bring the sample back", the quick answer's; the planner's is Load sample order.
    A test comment gave a made-up account a pronoun; it now uses the account's name. The new unit tests for the note,
    the language and the saved state were seen failing on the commit before; the tests that a fill wins over the kept
    order and that Save works again after an edit or a new settings version guard what already held. No figure
    changed.

- **2026-12-24 — A one-run change with a unit follows the units switch** (pull request 20)
  - Produced: on Plan an order, the units switch converted the order's lengths, on the screen and in an order kept
    while away (`convertLengths`), but not the values under *Changes for this run only*, and their rows showed no unit.
  - Wrong: a one-run cuttable width of 60 in stayed "60" after the switch to metric and was then sent as width_in
    23.622, that is 60 cm, a figure the person never meant; nothing on the row said which unit it was in.
  - Caught by: the separate review of pull request 19.
  - Decision: the owner's rule that the app must not show or send a wrong figure; reversible by reverting this pull
    request. The one-run values now go through the same conversion as the lines (`convertOneRun` in
    `lib/planKept.ts`, rounded to 6 decimals; a blank or unreadable value, a count and an on/off setting stay as typed),
    in the switch's watch and when a kept order comes back in other units; each row shows its unit beside its name, as
    the lines do, in English and Spanish (none for a count or an on/off setting). The browser test was pushed alone
    first and failed in CI on main's code, first on the missing unit label, then, reordered, on the figure sent (20 in
    sent as 20 cm); the unit tests (`one-run-units.test.ts`) were pushed alone next and failed on main's code too.
    Figures: only a one-run value with a unit, after a units switch, now sends the value the person meant; every
    other figure is identical.
  - The separate review's five findings, fixed in one commit. Undo kept the lengths in the units they had when the
    step was taken: remove a line, switch to metric, Undo, and the fields read "5" and "6" and were sent as 5.468 and
    6.562 yd. What Undo restores (a removed line, a paste, Clear the order, Load sample order) now carries the units it
    was typed in and is converted, the lines and the one-run values alike, when the switch moved since; it reads
    4.572 and 5.4864 m and sends 5 and 6 yd. Load sample order's Undo did not bring back the one-run changes the sample
    replaced: it now carries them, with the setting picked to add next, a kept fabric-type clash and its note. A units
    switch cleared the saved state, because the watch that clears it saw the converted fields as an edit, against its
    own comment, AC34 and the guide ("changing the language or the units does not"); the comment was the right one, so
    a switch that rewrote a field now marks that one change as the switch's and the saved order stays saved. A plan
    year's row read "Plan year year": a row shows no unit for a year, nor for a unit its name already holds as a word
    (in Spanish this also drops "capas" after "Altura de capas mínima preferida"); text only. New unit tests cover the
    rates per length (0.04 min/in reads 0.015748 min/cm and 1 $/yd reads 1.093613 $/m, sent within the 6-decimal
    rounding and read back exactly in US units), Undo after a switch, Load sample order's Undo and the saved state; all
    but the rates test failed on the code before the fix (the rates already converted). Only the values the person
    meant are sent now; every other figure is identical.

- **2026-12-24 — A browser check that the guide's example boxes wrap and show their answer** (pull request 21)
  - Produced: the Guide tab's worked examples, drawn as label and value grids, with no test of how they fit a
    screen.
  - Wrong: nothing measured whether an example box read whole without a sideways swipe at 360 px or 1280 px, or
    whether its last line, the expected answer, stayed in view, so a longer label or value could later cut a box
    with every check still green.
  - Caught by: the owner's final recheck of the four calculators.
  - Decision: "Fix all four" (the owner, Dec 24). Every box already wraps on main, in English and Spanish, at both
    widths, so no style changed; `tests/e2e/guide-examples.spec.ts` guards it from now on, and passed on main's code
    in CI before this entry was added. No figure, guide text or screen changed.

- **2026-12-24 — The guide's example boxes keep each number with its unit** (pull request 22)
  - Produced: the Guide tab's worked examples and quick answer, each label and value drawn as plain text that a
    narrow screen could break at any space.
  - Wrong: at 360 px in Spanish the quick answer's "Tela a surtir" read "660.3 yd, 5" on one line and "rollos" on
    the next, a number cut from the word it counts.
  - Caught by: the owner's final recheck of the four calculators, on the Mac.
  - Decision: "Fix all four, then done" (the owner, Dec 24). Each label and value is now drawn in pieces
    (`keepUnits`, `src/guide/parse.ts`): a number and the word right after it sit in one span that does not break,
    and the pieces join back to the text exactly, so the guide's text, its tests and every figure are unchanged.
    `tests/e2e/guide-units.spec.ts` reads every number token in every box at 360 and 1280 px, in English and
    Spanish, and fails if it and the next token land on two lines; it failed on main's code in CI, on that one
    box, before the fix. `tests/unit/guide-keep-units.test.ts` checks the pieces join back to every label and value
    of both guides.

- **2026-12-31 — The User Guide names the capacity answer in the hand-off file** (this pull request)
  - Produced: the capacity block in the hand-off file, with the guide still saying the file carries "minutes and
    quantities only".
  - Wrong: the guide's sentence (English and Spanish) no longer described the file.
  - Caught by: the reviewer agent.
  - Decision: settled by the agent: the sentence now says the file carries minutes, quantities and the capacity
    answer, never rates or costs; nothing else in the guide changed.

- **2027-01-01 — The quick answer says which cut details it used, and takes them on the card** (this pull request)
  - Produced: the quick answer put the sample's cut perimeter (120 in), panels and drill holes on every order, and said
    so only inside the folded "See how it's figured".
  - Wrong: cutting time follows the perimeter, so an order of anything but the sample's garment got the sample's cutting
    time with no sign on the answer card (the guide's Denim order reads 2.1 h at 120 in and 3.3 h at 240 in).
  - Caught by: the app audit of Jan 1, 2027.
  - Decision: the owner picked "Show and edit": one line on the card names the three values, and Change opens them
    there.
