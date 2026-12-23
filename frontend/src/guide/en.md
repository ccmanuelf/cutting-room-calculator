## Who this guide is for

This guide is for the PowerUser and the Admin, who set the calculator up for everyone else. Every value a calculation uses is under Settings, in a site profile, and can be changed there. Creator and Reader see the same values, read only; rates and costs stay hidden from them.

The methods follow published cutting room practice and were checked against published studies and worked examples. Every default is a starting point: change it to fit your own tables, crew and times. A value marked estimate is a starting figure until someone times it in your room.

## The quick answer

The app opens on one question: how long will this order take to cut? Under What you're cutting, type the marker length, the garments one marker holds and the fabric's name, a label that changes no figure. Then type the pieces for each color, or split a color by size (the sizes add up into the one marker), and pick the due date, one cutting shift a day. The answer gives the cutting hours, the shifts, the spreads and plies, the fabric to pull with its rolls, and the pieces to cut. The rest comes from the sample's line and your site's settings, so the figures are the full planner's for the same order. See how it's figured lists what it uses and each step; Open the full planner opens this order in Plan an order. A returning visit shows your last order, kept in this browser.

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

## Start from the sample order

On a first visit, Plan an order opens a sample order, a sweatshirt from a published case study, with the step-by-step guide on. While the sample is unchanged it keeps its published setting of 40 maximum plies; change any value and the order is yours, and your site's settings apply. Load sample order brings it back; clearing your own order, or removing a line, shows Undo for five seconds.

## Enter an order

A field marked with a star is required: item, color, fabric type, quantity and perimeter per piece, then pieces per marker and marker length when you have markers, or fabric per piece when you estimate. Every other field is optional and shows its default: drill holes 0, panels per piece 1. The answer updates while you type; nothing is saved until you press Save result. A line that is not complete yet is left out, and the answer says "at least" until it is. You can paste rows from a spreadsheet, and Enter on the last field adds a line. Product or style and a description are optional: they name what the numbers are for on the answer and every export, and they are labels: the calculation does not use them. Fabric type is a name you type: two names never share a spread, and each gets its own rolls.

## Read the answer

The answer is the cutting hours this order takes with your crews as they are. The crew sizes are fixed: a bigger order takes longer, never more people. Under it, the shifts of your shift length, and the tick bar against your planning horizon, 1 to 5 shifts. Past the horizon, the page says how many more cutting hours the order needs. The resource that sets the pace is named: the cutting crew, the support crew, the plotters, or the tables when relaxation is on.

The tiles follow the answer in the order a cutting room plans: whether the order fits the shift, the fabric to issue, the markers to request, the people, then the cost. The flow, the fabric to issue, the markers to request and their lay plan come next. People and minutes, the math and the settings this run used start folded, so the answer comes first: the math opens with Show how this was calculated, the others with Show, and each closes with Hide; See the math, or a step of the flow, opens what it points to. While folded, the minutes show their two totals and the settings say how many values are estimates; the settings open by themselves when a setting was changed for this run only.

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

Each spread is laid a little longer than its marker: lay length = (marker length) + (((2 ends) × (end allowance)) ÷ (36 in per yd)). Fabric = (plies in all) × (lay length), and rolls = round up of ((fabric) ÷ (roll length)), per fabric and color. In the example above, (80) × (8.055556) = 644.44 yd, and 644.44 ÷ 150 rounds up to 5 rolls.

## Markers: the lay plan

Each marker is repeated until every piece is cut: marker repeats = round up of ((quantity) ÷ (pieces per marker)). The repeats are split over as few spreads as the maximum plies allow: spreads = round up of ((marker repeats) ÷ (maximum plies)), then plies per spread = round up of ((marker repeats) ÷ (spreads)).

## Sizes on one marker

Lines of one fabric and color that name the same shared marker are cut from one marker, each size with its own pieces per marker. Give the marker length on one of them. The marker is repeated as often as its most demanding size needs: marker repeats = larger of (each line's marker repeats); the other sizes come out with a few extra pieces. Markers to request shows each marker with its sizes, sets, copies, color and plies.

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

For a quote, give fabric per piece instead of a marker. The calculator searches for a lay plan that fits the table and the maximum plies, with the fewest spreads it finds; when two plans tie on spreads, it prefers more plies per spread, or shorter lays if you pick that, and prefers 16 plies or more where the spreads allow. With Keep a style family together on, a spread carries one style. The marker length is then (pieces per ply) × (fabric per piece).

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

## People and minutes

Spreading = (plies in all) × ((fixed minutes per ply) + ((minutes per yard) × (lay length))). Cutting = (spreads) × (pieces per marker) × (((perimeter) × (minutes per inch)) + ((drill holes) × (minutes per hole))). Bundling and ticketing counts each stack once; with tickets per piece it adds a time per piece. The cutting crew spreads, loads rolls and cuts: cutting crew minutes = (spreading) + (roll loading) + (cutting). The support crew does the rest: support crew minutes = (bundling and ticketing) + (plotter handling), plus marker making when it is on. With a support crew of 0, the cutting crew carries all of it. The people section and its tile give the crews' hours of work on the order: crew work hours = ((cutting crew minutes) + (support crew minutes)) ÷ (60); in the worked example above, ((433.9493) + (49.992)) ÷ (60) = 8.0657 h.

## Cost

PowerUser and Admin see cost: each activity's minutes ÷ 60 × its rate, plus marker paper, then cost per piece = (order cost) ÷ (pieces cut).

## Settings for PowerUser and Admin

The site keeps one set of cutting values for every fabric: maximum plies (32 by default, from 1 up to 500), roll length, cuttable width, end allowance, relaxation time, the splice allowance (off by default) and the overproduction tolerance, which an item may set for itself. A fabric type picks none of them. Each saved change makes a new settings version, kept in the history with its note, and every result keeps the version it used. A value changed for one run only is marked on the result and comes back when you run it again.

## Exports

A saved result exports as a PDF report, an Excel workbook, CSV tables and a hand-off file for another app. Every figure in the workbook is a formula on its Inputs sheet: change an input there and every sheet follows. Reports print the time in your own time zone. The hand-off file carries minutes and quantities only, never rates or costs. The full tables follow the answer's order: capacity, fabric and rolls, the markers (marker list, spreads and order lines), minutes, cost, then the settings this run used and the flags.
