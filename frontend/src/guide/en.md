## Who this guide is for

This guide is for everyone who uses the calculator: the line leader who asks how long an order takes, the planner who builds the lay plan, and the PowerUser and Admin who set the calculator up for everyone else. Every value a calculation uses is under **Settings**, in a site profile. What each role may do is under *Sign-in and roles*.

The methods follow published cutting room practice and were checked against published studies and worked examples. Every default is a starting point: change it to fit your own tables, crew and times. A value marked estimate is a starting figure until someone times it in your room.

## Sign-in and roles

Used by one person, the calculator needs no sign-in, and the line beside the tabs reads **Solo mode · Admin**. Used by a team, each person signs in with a **User name** and **Password** and presses **Sign in**; the bar then shows the name and role, with **Sign out**. A sign-in lasts 12 hours. A wrong name or password is refused; after 5 wrong tries for one user name within 15 minutes, that name waits up to 15 minutes.

A **Reader** sees **Saved results** and their downloads, **Settings** read only, without rates and costs, and this guide; **Quick answer** and **Plan an order** show a note instead of their inputs. A **Creator** also uses the **Quick answer**, plans and saves orders, and uses **Run again with these inputs** and **Try it**. A **PowerUser** also changes settings, adds site profiles, makes changes for one run only, sets an item's own overproduction tolerance, and sees rates and costs. An **Admin** does all of that and manages **Accounts**.

## The app bar

**API connected** says the page reaches the calculator's server; **API not reachable** says it does not. It is checked when the page opens and when you come back to it; a page that can't reach the server when it opens says so instead of showing its tabs. **yd · in** and **m · cm** switch lengths between yards and inches and meters and centimeters: what you see and type is converted, a number already typed keeps its size, and no result changes. **EN** and **ES** switch the language of the page and of the exports. **Dark** switches dark mode; **Motion** turns the page's movement on or off, and starts off when the device asks for less motion. This browser remembers each choice. A table wider than the screen, in the answer, in **Settings** or in **Accounts**, scrolls inside its own box, with the hint "Scroll sideways to see every column".

## The quick answer

The app opens on **Quick answer**, for every role, with one question: how long will this order take to cut? Under **What you're cutting**, type the **Marker length**, the **Garments per marker** and the **Fabric**'s name, a label that changes no figure. A value that can't be used says why beside its field: **Needed**, **Type a number**, **Can't be negative**, **Use a whole number** (garments per marker) or **Must be more than 0**; the answer waits until the three can be used. Under **Pieces for each color**, type each **Color** and its **Pieces**. **Split by size** gives a box for each size, S to 2XL, that add up into the one marker (until you type a size, the line keeps its total); while it is split, the **Pieces** box shows their sum and is not typed in; **Use one total** goes back. **Add a color** adds a line, and the X removes one, with **Undo**. A line with no color, or with pieces that are not a whole number, says so and is not counted until it is fixed. Then pick **When is it due?**, **Today** to **In 5 days**, one cutting shift a day.

The answer gives the cutting hours and the shifts, **Spreads × plies** (or **Spreads** and the plies in all, when the spreads differ), **Fabric to pull** with its rolls, and **Pieces to cut**, against the order. A line under them says it fits before it's due, or how many more shifts with the same crew it needs, or which line is not counted yet; while a line is not counted, the answer reads **At least this much cutting time**. When a spread is longer than the table, the answer reads "Cutting hours, if the long lays fit" and the line under it names the spread and how far past the table it runs, or how many spreads are longer than the table. When the calculator can't plan the order, a message under the answer says why. A line on the answer names the cut perimeter, panels and drill holes per garment it used, the sample's until you change them: **Change** opens **Cut perimeter**, **Panels** and **Drill holes** there, and cutting time follows the perimeter. The rest comes from your site's settings, so the figures are the full planner's for the same order.

**See how it's figured** lists **What it uses** and each step with this order's numbers, then a line naming what sets the pace, such as "The cutting crew sets the pace."; at its end, **Open the full planner** opens this order in **Plan an order**. The quick answer never saves a result: save it there. A first visit starts from the sample order: **Start my own order** clears its colors, and **Bring the sample back** brings back its marker, fabric, color, pieces and due date. Your last order is kept in this browser, one per person. On a phone, a bar at the bottom shows the answer until you reach it. If the page can't reach the calculator's server, the screen says so instead of its inputs.

```quick
Marker length: 8.749 yd
Garments per marker: 8
Fabric: Denim
Color: Navy
Pieces: 600
When is it due?: Tomorrow
=> Cutting time for this order: 2.1 hours of cutting
=> Spreads × plies: 3 × 25
=> Fabric to pull: 660.3 yd, 5 rolls
=> Pieces to cut: 600, as ordered
```

## Plan an order: start from the sample

**Plan an order** is the full planner. It opens with the last order you saved; with none saved, it opens a sample order, a sweatshirt from a published case study. Moving to another tab and back keeps the order you were typing, saved or not: its lines, choices, name, product, description and *Changes for this run only*, and the answer is figured again on the settings as they are then. An order you saved still reads **Saved**, unless the site's settings changed meanwhile. Signing out, or reloading the page, drops it: the planner then opens with the last order you saved (or the sample), and another person signing in never sees it. Clearing the order still asks first, as below. The **Step-by-step guide** switch starts **On** and this browser remembers it: it points at the next field to fill, tells the story of the answer in words, and says who sets the settings. While the sample is unchanged it keeps its published setting of 40 maximum plies; change a line or a choice (the planning horizon aside) and the order is yours, and your site's settings apply. **Site profile**, on the same bar, picks the site whose settings the plan uses.

**Start my own order** clears the sample. **Load sample order** brings it back; if you had an order of your own, **Undo** brings that back, with its changes for this run only. Every Undo brings the lengths back in the units the page shows then, even if you switched units in between. **Clear the order** asks first, "Clear all N lines of your order?": **Clear the order** clears the lines, the name, the product and the description and resets the choices but the planning horizon, and **Keep editing** (or Escape) keeps it. After a clear, **Undo** shows for five seconds; every Undo note stays while the pointer or the focus is on it, and Escape closes it, as does moving to another tab. The Undo after a clear, a sample load or a paste also closes at your next edit, so it never takes that edit away.

## Enter an order

Each line is one item, size and color. A field marked with a star is required: **Item**, **Color**, **Fabric type**, **Quantity** and **Perimeter per piece**, then **Pieces per marker** and **Marker length** under **I have markers**, or **Fabric per piece** under **Estimate markers**. Every other field is optional and shows its default: **Drill holes** 0, **Panels** 1 (panels per piece). PowerUser and Admin also see **Overproduction allowed, %**, an item's own tolerance. A number takes a point or a comma for decimals. A field that can't be used says why: **Needed** (once you have typed in it), **Type a number**, **Can't be negative**, **Use a whole number**, **Must be more than 0** or **At least 1**.

The answer updates while you type; there is no Calculate button, and nothing is saved until you press **Save result**. A line that is not complete yet is left out: the answer says "at least", names the line not counted yet, and, before any line is complete, the line and field to go to. While a line is not complete, only the answer and *Where the shift goes* show: the tiles and every table below them wait, with the note "Lines that are not complete are left out until they are." **Fabric type** is a name you type: two names never share a spread, and each gets its own rolls.

## Lines and names

**Add line** adds a line with the last line's fabric type, as Enter on the last field does. **Duplicate line N** (the copy button) copies a line just under it; **Remove line N** (the X, when there are two lines or more) removes it, with **Undo**. **Order name** names the saved result; left blank, the result reads "Untitled order". **Product or style** and **Description** name what the numbers are for on the answer and on every export. All three are labels: the calculation does not use them. The order name and the product take up to 120 characters each and the description up to 240, each one line of text.

## Paste rows from a spreadsheet

Copy rows from a spreadsheet and paste them into a field of a line: each row fills a line, its cells filling the fields in order from that field, and lines are added as needed. When the first row holds two or more column names (the field names, or common ones such as qty, style or perimeter), the columns are matched by name, and the other columns are left out; without such a row, cells past the last field are left out. A unit typed with a number (yd, in, pcs, %) is dropped. A value that can't be read is left empty and marked on its field until you type in it: "Pasted "abc" is not a number", or, in a field that takes decimals, that "8,749" could be thousands or a decimal, to type with a point. A note says how many rows were pasted and how many values to check, with **Undo the paste**.

## Run choices

At the foot of the order, **Ticketing** is **Per stack** (the default) or **Per piece**; per piece adds a ticketing time for each piece (*People and minutes*). **Planning horizon** is the shifts the answer is measured against, 1 to 5, set with **One shift less** and **One shift more**. **Allow cutting over the order**, off by default, lets an estimated plan cut more pieces than ordered, up to the overproduction tolerance (the site's, or an item's own); off, an estimate cuts exactly the order where it can.

Under **Estimate markers** only: **When plans tie on spreads, prefer** **More plies per spread** or **Shorter lays**, with a line that says what each does; **Keep a style family together**, on by default (*Estimate before the markers exist*); and, on each line, **May share spreads**, on by default: off, that line gets spreads of its own. When the site's **Marker making (nesting)** has a value, each line shows **New marker to nest**, and only those lines count marker making minutes.

## Changes for this run only

PowerUser and Admin see **Changes for this run only** under the lines: **Pick a setting**, press **Add**, and type the value this run uses, or tick it for an on/off setting; the X beside it removes it. Each value shows its unit beside its name, unless the name already says it (a count, an on/off setting, the plan year), and follows the units switch, as the lines do: a cuttable width of 60 in reads 152.4 cm, and the run uses the same width either way. The site's settings stay as they are. The answer and the saved result keep the change, and so does **Run again with these inputs** when a PowerUser or Admin uses it, and **Settings this run used** marks it **This run only**. A result saved before the cutting values became one set, run again, brings its fabric type's changes back on the one set, with a note that they now cover every line.

## Read the answer

The answer is the cutting hours this order takes with your crews as they are. The crew sizes are fixed: a bigger order takes longer, never more people. Under it, the shifts of your shift length, and the tick bar against your planning horizon, 1 to 5 shifts. A chip says whether the order fits the horizon; past the horizon, the page says how many more cutting hours, and about how many more shifts, the order needs with the same crews. "Set by the" names the resource that sets the pace, the cutting crew, the support crew, the plotters, or the cutting tables when relaxation is on, with its hours of work against its hours in a shift. The next line names the product, or says the order names none. When a spread is longer than the table, the answer reads "Cutting hours, if the long lays fit" and names the spread and how far past the table it runs.

The tiles follow the answer in the order a cutting room plans: whether the order fits the shift, the fabric to issue, the markers to request, the people, then the cost. The flow, the fabric to issue, the markers to request and their lay plan come next. People and minutes, the math and the settings this run used start folded, so the answer comes first: the math opens with **Show how this was calculated**, the others with **Show**, and each closes with **Hide**; **See the math**, or a step of the flow, opens what it points to. While folded, the minutes show their two totals and the settings say how many values are estimates; the settings open by themselves when a setting was changed for this run only.

## Where the shift goes, the tiles and the flow

**Where the shift goes** puts each resource against its hours in the horizon: the cutting crew, the support crew when the site has one, the plotters, and the cutting tables, which count only when relaxation is on. The one that sets the pace is marked **Sets the pace**; past the horizon its bar turns amber and says how many more hours it needs.

The tiles are **Shifts**, **Capacity, this mix** (pieces a week, plies a week and pieces an hour), **Fabric** (per piece, rolls and fabric and color groups), **Markers to request** (spreads and plies), **Crew work hours** and, for PowerUser and Admin, **Cost per piece**. A tile's tag says CRP, a capacity figure, or BOM, a bill of materials figure; the cost tile's says PowerUser. **How the answer was made** shows four steps, order, lay plan, minutes and cutting hours, each a link to its part of the page; with the guide on, a note tells the same story in words. **The math behind every number** gives each formula in words, then this order's numbers in it: work the innermost parentheses first. **Settings this run used** lists every value as the calculation took it, marking **This run only**, **Sample's own setting** and **Estimated**.

## Save the result

**Save result** keeps the answer as a saved result, with the settings version it used; it waits while a line is not complete. A note says "Saved as result N.", the button reads **Saved**, and the **Download** buttons appear beside it (*Exports*). Any change to the order makes a new, unsaved answer, and **Save result** works again; changing the language or the units does not. When the calculator can't plan the order, for example when no plan fits the tolerance, a message under the answer says why.

## Cutting hours and capacity

The cutting hours come from three resources: cutting crew shifts = ((cutting crew minutes) ÷ (60)) ÷ ((shift) × (cutting crew) × (efficiency)); support crew shifts and plotter shifts work the same way, with marker printing on the plotters. Cutting hours = (larger of them) × (shift), shown in the answer to one decimal. With a support crew of 0, the cutting crew carries all of it. Pieces per week = ((pieces cut) × ((hours per week) ÷ (shift))) ÷ (shifts needed): what the room cuts in a week at this order's mix. The example runs one order through every step; the sections after it show how the fabric, the markers and the people's minutes are worked out.

```example
Line 1, Item: Product 1
Line 1, Size: M
Line 1, Color: Navy
Line 1, Fabric type: Body
Line 1, Quantity: 4800
Line 1, Pieces per marker: 60
Line 1, Marker length: 8
Line 1, Perimeter per piece: 72
Maximum plies for this run: 40
=> Cutting hours: 4.52 h
=> Cutting hours, as the answer shows them: 4.5 h
=> Pieces per week: 48846
=> Fabric, yd, marker 1: 644.44
=> Rolls, Body · Navy: 5
=> Lay length, yd, marker 1: 8.055556
=> Marker repeats, line 1: 80
=> Spreads, marker 1: 2
=> Plies per spread, marker 1: 40
=> Cutting crew minutes: 433.9493
=> Support crew minutes: 49.992
=> Crew work hours: 8.0657 h
```

## Fabric and rolls

Each spread is laid a little longer than its marker: lay length = (marker length) + (((2 ends) × (end allowance)) ÷ (36 in per yd)). Fabric = (plies in all) × (lay length), and rolls = round up of ((fabric) ÷ (roll length)), per fabric and color. In the example above, fabric = (80) × (8.055556) = 644.44 yd, and rolls = round up of ((644.44) ÷ (150)) = 5. **Fabric to issue** lists each fabric and color with its fabric, rolls and roll length, and a total when there are two or more.

## Markers: the lay plan

Each marker is repeated until every piece is cut: marker repeats = round up of ((quantity) ÷ (pieces per marker)). The repeats are split over as few spreads as the maximum plies allow: spreads = round up of ((marker repeats) ÷ (maximum plies)), then plies per spread = round up of ((marker repeats) ÷ (spreads)).

**Markers to request** lists each marker to make or print, with its style, size, sets, copies (identical spreads are one marker with copies), color, plies and length. **Lay plan** draws each fabric and color's spreads on the table, then lists each spread's marker, plies, lay length, pieces per ply and pieces. A chip says the pieces cut for the pieces ordered, or the extra pieces and whether they are inside the overproduction tolerance; another counts the pieces for splices, and a lay longer than the table is drawn past it and named. With **Allow cutting over the order** off, extra pieces that a marker's own sizes make read "from the marker; overproduction is off". A line under the plan gives the end allowance in each lay and the most plies a spread takes.

## Sizes on one marker

Lines of one fabric and color that name the same **Shared marker** are cut from one marker, each size with its own pieces per marker. Give the marker length on one of them. The marker is repeated as often as its most demanding size needs: marker repeats = larger of (each line's marker repeats); the other sizes come out with a few extra pieces. Markers to request shows each marker with its sizes, sets, copies, color and plies.

With the splice allowance on, each roll join on a known marker costs one marker's pieces, so the plan adds them: rolls before the allowance = round up of (((marker repeats before the allowance) × (lay length)) ÷ (roll length)), and roll joins = (rolls before the allowance) − (1). Estimated markers get no splice allowance.

```example
Line 1, Item: Product 3
Line 1, Size: S
Line 1, Color: Navy
Line 1, Fabric type: Body
Line 1, Quantity: 100
Line 1, Pieces per marker: 2
Line 1, Marker length: 6
Line 1, Perimeter per piece: 60
Line 1, Shared marker: M1
Line 2, Item: Product 3
Line 2, Size: M
Line 2, Color: Navy
Line 2, Fabric type: Body
Line 2, Quantity: 120
Line 2, Pieces per marker: 3
Line 2, Perimeter per piece: 64
Line 2, Shared marker: M1
=> Marker repeats, marker 1: 50
=> Spreads, marker 1: 2
=> Plies per spread, marker 1: 25
=> Pieces cut, line 2, marker 1: 150
=> Fabric, yd, marker 1: 302.78
```

## Estimate before the markers exist

For a quote, pick **Estimate markers** and give fabric per piece instead of a marker. The calculator searches for a lay plan that fits the table and the maximum plies, with the fewest spreads it finds; when two plans tie on spreads, it prefers more plies per spread, or shorter lays if you pick that. It also prefers spreads of at least the **Preferred lowest ply height** in Settings (16 plies by default), a preference a small order goes below. With **Keep a style family together** on, a spread carries one style. The marker length is then (pieces per ply) × (fabric per piece).

```example
Line 1, Item: Product 2
Line 1, Color: Navy
Line 1, Fabric type: Body
Line 1, Quantity: 220
Line 1, Fabric per piece: 0.45
Line 1, Perimeter per piece: 60
=> Marker length, yd, marker 1: 4.5
=> Pieces cut, line 1: 220
=> Fabric, yd, marker 1: 100.22
```

## Plan ply heights across sizes

The quick plan plans each line on its own, and lines that land on the same ply height share a spread. The calculator then plans the ply heights of every line in a fabric and color together, so that pieces cut for a line = sum over its spreads of ((pieces per ply) × (plies)). This plan replaces the quick plan only when it needs fewer spreads, cuts fewer pieces over the order, or has fewer spreads under the **Preferred lowest ply height**, in that order; otherwise the quick plan stands. The page shows the quick plan at once and the new plan within 30 seconds, with a line saying how many spreads it saved. The public demo shows the quick plan only. Below, the quick plan needs two spreads (25 plies of 4 small, 30 plies of 8 medium); planned together, one spread of 20 plies with 5 small and 12 medium cuts both lines exactly.

```example
Line 1, Item: Shirt
Line 1, Size: S
Line 1, Color: Navy
Line 1, Fabric type: Body
Line 1, Quantity: 100
Line 1, Fabric per piece: 0.5
Line 1, Perimeter per piece: 60
Line 2, Item: Shirt
Line 2, Size: M
Line 2, Color: Navy
Line 2, Fabric type: Body
Line 2, Quantity: 240
Line 2, Fabric per piece: 0.5
Line 2, Perimeter per piece: 60
=> Marker length, yd, marker 1: 8.5
=> Plies in all, marker 1: 20
=> Pieces cut, line 1, marker 1: 100
=> Pieces cut, line 2, marker 1: 240
```

## People and minutes

Spreading = (plies in all) × ((fixed minutes per ply) + ((minutes per yard) × (lay length))). Cutting = (spreads) × (pieces per marker) × (((perimeter) × (minutes per inch)) + ((drill holes) × (minutes per hole))). Bundling and ticketing counts each stack once; with tickets per piece it adds a time per piece. The cutting crew spreads, loads rolls and cuts: cutting crew minutes = (spreading) + (roll loading) + (cutting). The support crew does the rest: support crew minutes = (bundling and ticketing) + (plotter handling), plus marker making when it is on. With a support crew of 0, the cutting crew carries all of it. The people section and its tile give the crews' hours of work on the order: crew work hours = ((cutting crew minutes) + (support crew minutes)) ÷ (60); in the worked example above, ((433.9493) + (49.992)) ÷ (60) = 8.0657 h.

**People and minutes** shows each activity's minutes as bars and in a table, with how each is counted, its resource and, for PowerUser and Admin, its cost; pick a bar or a row to link them. Marker printing is plotter machine time, its own resource, apart from the crews' time and their total.

## Cost

PowerUser and Admin see cost: activity cost = ((activity minutes) ÷ (60)) × (its rate); marker paper = (marker yards) × (marker paper and printing per yard); order cost = (sum of the activity costs) + (marker paper); cost per piece = (order cost) ÷ (pieces cut). Creator and Reader never see rates or costs, on the page or in an export.

## Saved results

**Saved results** lists every result anyone saved, newest first, with its **Result** number, **Order**, **Site profile**, **Ordered** and **Cut** pieces, **Run by** and when it was **Saved**; with none saved, it reads "No rows to show". A saved result never changes. Pick one to open it under the list: the same answer, tiles, fabric, markers, lay plan, minutes, math and settings the planner showed, in the page's language and units, with who saved it and when, its site profile and settings version, any values **Changed for this run**, and its **Download** buttons. A setting added to the calculator after it was saved reads **Before this setting**. **Run again with these inputs** (Creator and up) opens the same order in **Plan an order**, on today's settings. It keeps the one-run changes only for a PowerUser or Admin; a Creator's run follows the site's settings. A result saved by an earlier version of the calculator keeps its numbers but has no marker list, math or exports; run it again to get them.

## Settings

**Settings** shows one **Site profile** at a time, with its version and who saved it when. Its values come in groups: **Capacity** (shift hours, plan year, hours per week, efficiency, table length, tables, cutting crew, support crew, plotters), **Times** (each activity's minutes, and the preferred lowest ply height), **Cutting values**, and **Rates and costs**, shown to PowerUser and Admin only. Each value has its unit, a note, and where it comes from: **Default**, **Estimated**, **Legal maximum** or **Entered**; **Estimate until timed** marks a starting figure. A blank **Hours per week** uses the legal maximum for the **Plan year**, and a blank **Marker making (nesting)** keeps marker making off. Creator and Reader see the values read only.

The site keeps one set of cutting values for every fabric: maximum plies (32 by default, from 1 up to 500), roll length, cuttable width, end allowance, relaxation time, the splice allowance (off by default) and the overproduction tolerance, which an item may set for itself. A fabric type picks none of them.

A PowerUser or Admin types a new value, or ticks **On**, and presses **Save as a new version**; the value then reads **Entered**, and the button reads **Saved** until the next change. A save is refused, saying why, when nothing changed, when a value that is needed is left blank or can't be read as a number, for a negative number, a fraction where a whole number is needed, a 0 where a count or length must be above zero, maximum plies over 500, efficiency over 100%, or hours per week of 0 or above the plan year's legal maximum. Each saved change makes a new settings version, listed in **Version history** with who saved it, when, and a note naming what changed, and every result keeps the version it used. Under **New site profile**, type a **Profile name**, up to 80 characters and not already in use, and press **Copy from** to start it from the profile on screen.

## Exports

A saved result exports from its **Download** buttons, beside **Save result** once it is saved and on the result in **Saved results**: **Report (PDF)**, **Workbook (Excel)**, **Tables (CSV)** and **Hand-off file (JSON)** for another app. The report, the workbook and the tables come in the page's language and units; the hand-off file is always in English and US units. Every figure in the workbook is a formula on its Inputs sheet: change an input there and every sheet follows. Reports print the time in your own time zone. Rates and costs are in an export only for PowerUser and Admin; the hand-off file carries minutes, quantities and the capacity answer, never rates or costs. The full tables follow the answer's order: capacity, fabric and rolls, the markers (marker list, spreads and order lines), minutes, cost, then the settings this run used and the flags. A failed download says so: try again.

## The Guide tab and Try it

**Guide** is this guide, in the page's language, for every role. The quick example shows a quick answer's inputs and figures. Each worked example lists its inputs and the results the calculator gives for them, and the app's tests check those results against the calculator on every build. **Try it** (Creator and up), on each worked example but not the quick example, opens the example in **Plan an order**, named "Guide example". The first example sets its own maximum plies: a PowerUser or Admin gets them as a change for this run only; for a Creator the example says the result follows the site's setting. When your settings differ from the ones the example was worked with, the planner says your numbers may not match the guide's.

## Accounts

**Accounts**, for the Admin only, sets who uses the calculator. With one person, type **Your Admin user name** and a **Password** and press **Switch to team use**: the app makes that Admin, turns sign-in on and signs you in. **Switch back to one person** turns sign-in off and ends every sign-in. Under **People**, each person's **Role** and **Active** box change at once, and **Set password** asks for a new password. Clearing **Active**, or a new password, signs that person out. To add someone, type a **User name**, a **Password** and a **Role** (Creator unless you pick another), and press **Add person**. A user name is 2 to 40 letters, digits, dots, dashes or underscores, not already taken; a password has at least 10 characters. Nobody is deleted, and the calculator always keeps one active Admin.

## Where your data stays

Settings, accounts and saved results stay in the calculator's own database, on the computer that runs its server; exports are files you download. The quick answer's last order, and the language, units, dark mode, motion and guide switch, stay in this browser. The order **Plan an order** keeps while you move between tabs stays only in the open page. Nothing is sent anywhere else. On the public demo, what you type goes to the demo's server; on the demo's free host, which loses its disk when it sleeps, restarts or redeploys, your runs and last order are kept only until then, and they are not shown to other visitors; settings change for your own run only.
