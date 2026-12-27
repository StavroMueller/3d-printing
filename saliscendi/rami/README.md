# Rami: branches of the door

**Kept as a record.** On 2026-12-27 the owner looked at all of these and went back to Specchio: "this
experiment was fun but the original design is better. save the forks." Nothing here is being built.

Three side designs for an Arts and Crafts bungalow with dark shellacked fir trim. Each changes the slide
holder itself. None replaces Specchio, the tile the door is built with. Modelled and checked; nothing printed. Only Nuvola
is sliced and has a proof plate.

Each generator writes its STLs and one picture here:

```bash
python3 -I saliscendi/rami/nuvola.py
```

`comune.py` holds the drawing, export and check helpers the three share.

| | Nuvola | Piolo | Vetrata |
|---|---|---|---|
| Idea | a cloud lift in the bars over and under each slide; the lower lift is the finger scoop | the dowel leaves the web and becomes a wooden rung behind each slide's head | slides in pairs between pierced piers: two, four, two across |
| Slides | 100 | 100 | 80 |
| To print | 25 tiles, 16 pegs | 25 tiles | 20 tiles: 10 left, 10 mirrored |
| Tile | 152 x 166.5 x 12.5 mm, 55.6 cm3 | 152 x 154 x 15 mm, 48.4 cm3 | 190 x 166.5 x 12 mm, 108.7 cm3 |
| Dowels | 5 | 10 | 5 |
| Frame | as Specchio | top rail becomes a 2x4; rows are 77 mm apart | as Specchio |
| Door | 800 x 2007.5 mm | 800 x 2002 mm | 800 x 2007.5 mm |

Specchio's tile is 57.2 cm3. All tiles are one solid, fit the bed and need no supports. In all three the slide
goes in by the same lift and drop, and the pose search gives the same result: 2.1 mm of lift to come out.

## Where the owner stands

- Likes Nuvola. It is sliced (PETG): tile 3 h 21 min, 68 g; peg 8 min, 0.7 g; the door is about 86 h and
  1.7 kg. `nuvola-proof.stl` (a 1 x 2 tile, a 1 x 1 tile and two pegs; 2 h 36 min, 50 g) tests the slide's
  fit, both lifts, the rod hole, the ridge in its groove and a peg at a seam.
- Does not want Piolo's ten dowels.
- Specchio is still the door until the owner says otherwise.

## Unproven

- **Nuvola.** The pegs' press fit. Whether a 2.2 mm lift reads from across a room: in the picture it shows
  close up and is lost at door scale. The lift cannot grow without more room above the slide's head.
- **Piolo.** The pose search treats the rear stop as a flat wall, so the rung itself was checked only by
  overlap: a slide pushed 1.5 mm back meets it. The rung has 0.28 mm of play in its hole. Ten dowels through
  eleven uprights each. The 2 mm half-webs at tile seams in brittle wood-fill PLA. Whether the top rung,
  5.5 mm under the top rail, clears the rail screws and the top hinge.
- **Vetrata.** Glare: the slits in the piers are bare light beside film. The 2.4 mm fin between a pair. At
  door scale the piers look like film sprocket holes. The piers do no mechanical work.

## The designer's ranking

1. Piolo: real stained wood in the lattice, a square grid, a heavier top rail, the least plastic.
2. Nuvola: the cheapest change, best seen from close by. Its scoop and pegs could go onto Piolo's front.
3. Vetrata, as drawn, is the one to drop: 20 fewer slides and twice the plastic.

## Second round: three iterations on Nuvola

The owner asked for more style, with one iteration off the perfect grid, and offered lithophanes. All three
keep the frame, the 800 x 2007.5 mm door and 5 dowels. Modelled and checked; not sliced, not printed.

| | Cumulo | Foglia | Mattone |
|---|---|---|---|
| Idea | the cloud lift over each slide grows from 2.2 to 5.2 mm, on both faces | a lithophane ginkgo pane, the size of a slide, for cells with no photograph | every second row stands half a cell to the side, like running-bond tile |
| Tile | new: 15.5 mm deep, 74.6 cm3 | Nuvola's, unchanged | three kinds: left 5, Z 15, right 5; up to 190 mm wide |
| Other prints | 16 pegs | 16 pegs; 4 panes in a pale translucent filament | none: no pegs |
| Slides | 100 | 96 with 4 panes (90 with a full top row of 10) | 95 |
| Proof plate | `cumulo-proof.stl` | `foglia-proof.stl`, a thickness wedge | `mattone-proof.stl` |

- **Cumulo.** `swing.py` says its slide does not go in, because that search never lets the foot drop below
  the seat line. `comune.come_out_lift` is the same search with the foot free to drop once it is in front of
  the face; by it the slide goes in and needs 1.95 mm of lift to come out. Loading rests on that search until
  a proof is printed. The head bar ends in a 1 mm nose, in brittle wood-fill.
- **Foglia.** The pane is 70.1 mm square, 0.62 to 2.30 mm thick in the picture, 2.9 mm at the rim. Turned over
  or rotated, one STL gives eight leaves. It is also the blank for any empty cell. The lit picture in
  `foglia.png` is a guess; the 0.6 mm nozzle limits its fineness. This is the one part that depends on a
  translucent filament: the owner offered that exception.
- **Mattone.** Rows stay level, so the same five straight dowels run through. The rod hole is split along the
  lap seam for 38 mm of each tile, and the Z's arms overhang 38 mm. Lapped rows end in a dark half-cell blank
  at each stile.
- **Nuvola itself:** only 0.3 mm of plastic stands behind the rod where the rear V line crosses it (checked
  by probe). Cumulo leaves more. Fix before printing Nuvola's proof.

The designer would build Foglia panes on Cumulo tiles, and drop Mattone unless the door should read as
hearth tile. Foglia and Cumulo combine: one tile, one peg, one pane.

## Third round: Squadra, out of an argument

**Dead as drawn:** it needs a 24 x 48 in canvas, and the owner's 30 x 40 in canvas is not negotiable.

The owner had a critic argue with the designer, who "isn't thinking outside the box enough". The critic's
point: shrunk to a thumbnail, every branch above is the same square of slides over a canvas. The result is
`squadra.py`. Modelled and checked; not sliced, not printed.

- **The figure.** A post of slides two cells wide stands at the hinge stile from the floor to the mid rail.
  A beam of slides ten wide and seven rows deep crosses the top. One painting fills the angle.
- **The corner.** In the beam's two lowest rows the photographs stop short of the far stile (five, then
  eight), and seven lithophane panes take the rest: one ginkgo branch drawn across all seven.
- **Counts.** 93 slides, 7 panes, 36 tiles (15 beam 2 x 2, 5 beam 2 x 1, 15 post 2 x 1, 1 plinth), 12 pegs,
  4 dowels (3 across the beam, 1 upright in the post). 12 STLs and a proof plate. Door 800 x 2001.2 mm.
- **The cell** is Cumulo's, 20.5 mm deep, with openings that widen toward the rear face.
- **What it costs the owner.** One 24 x 48 in canvas a face in place of 30 x 40 in, with a 2x2 filler under
  it. Seven screws through the stiles into printed holes. One hole in the bottom rail for the upright dowel.
- **`HINGE`** in `squadra.py` is "left" or "right"; the door and the panes mirror with it.
- **`squadra-tones.json`** gives a darkness from 0 to 1 for each of the 93 cells, to sort negatives against:
  darkest in the post and at the corner, lightest at the far low end of the beam.
- **Heights on the hinge stile**, from the door's bottom, to check against the hinge cutouts: rod holes at
  1550.4, 1715.4 and 1880.4 mm; screws at 351.1, 598.6, 846.1, 1093.6, 1341.1 and 1463.1 mm.

Unproven: loading rests on `come_out_lift`, as for Cumulo. The post is 15 tiles on one dowel and five
screws into brittle wood-fill. The beam's lowest row has no rod. The lit panes are a guess. The designer's
own reading: the L reads at once; the stepped corner is a modest pale notch; the upright dowel shows only
from the rear; the deep rear face is an arm's-length effect.

## Fourth round: Scandola, depth

The owner: "what about using depth as a design element? No reason the slides have to exist on the same
plane." `scandola.py` keeps the 30 x 40 in canvases, the frame, 100 slides and 5 dowels. Modelled and
checked; not sliced, not printed.

- Every second row of slides sits 13 mm deeper inside a 26 mm tile. Front rows are 9.3 mm behind the frame's
  front face, deep rows 22.3 mm. Nothing stands proud of the frame.
- Each face is the cast of the other: a row that is deep from the front lies just under the rear face.
- One tile kind (25 of them, 86.6 cm3 each; Nuvola's is 55.6) and 16 pegs.
- A deep cell's front is a well as wide as the slide, its floor and roof sloped so the slide tilts in and a
  finger reaches the scoop. Both pose searches pass for both rows.
- Straight on in flat light it is the same picture as Nuvola. The depth shows as five dark and five light
  bands under light from above, and from an angle. The rear, with full-width shelves and troughs, is the
  stronger face.
- Why 13 mm and not more: the wells and the cloud lifts both cut into the 16.7 mm bar between rows, and
  1.9 mm of flat bar is left at mid-cell. Two deep rows cannot be vertical neighbours.

**Defect, found later by the designer and not fixed:** the rod hole breaks into the roof of each deep well
over the width of the cloud lift (about 0.5 mm by arithmetic). Do not print Scandola as it is; Scacchiera's
two-piece lift cut is the fix.

Unproven: a fingernail reaching 16 mm into a well. The thin bar and the deep uprights in brittle wood-fill.
Under an overhead lamp about 16 mm of the top of each deep slide is in shadow. Not built: a chequer of deep
and front cells (also one tile kind), and a profile stepped across the door (three kinds).

## Fifth round: Scacchiera and Bugnato

The owner asked for the chequer, then: "you could tilt each piece diagonally from corner to corner to make
bubbly 3d shapes. you're not being creative enough". Both keep the 30 x 40 in canvases, the frame, 100
slides, 5 dowels and one tile kind. Modelled and checked; not sliced, not printed.

| | Scacchiera | Bugnato |
|---|---|---|
| Idea | deep and front cells alternate both ways, planes 19 mm apart | each slide is turned 16.9 degrees about its diagonal; four make a pyramid, one to a tile |
| Tile | 152 x 166.5 x 32 mm, 135.8 cm3 | 152 x 170.8 x 39.7 mm, 125.6 cm3 |
| Pegs | 16 | none; printed tongues key the rows |
| Relief | 19 mm between planes, all inside the frame | 33 mm from hollow to peak; the 25 peaks stand 2 mm proud of the frame's front face |
| Rear face | the cast of the front | flat, with 25 square funnels |
| Prints | front face down | rear face down, pyramid up |
| Lift to take a slide out | 2.05 mm | 1.53 mm |

- **Scacchiera.** Straight on in flat light it is Nuvola. Under a lamp it becomes a chequer of wells and
  flush cells, on both faces. Half the slides sit at the bottom of 22 mm wells: finger reach is worse than
  Scandola's, and a 45 degree lamp shades 25 mm of each deep slide.
- **Bugnato.** In a tile the two upper slides lean back on a ledge and the two lower ones lean forward
  against a sloped catch. The way in and out was searched in the facet's own axes and replayed in 3D against
  the tile and its neighbours. Within 60 mm of the stiles and top rail the surface stays inside the frame.
  Foreshortening is 4.3 percent along the fall line.
- **Bugnato, unproven.** The gravity hold is reasoned, not simulated, and has less margin than Nuvola's. A
  forward-leaning slide can knock back up to 4 mm at its head. The 17 degree faces print in visible
  terraces. Walls 2.4 mm thick and up to 40 mm tall in brittle wood-fill. The proud peaks against a door
  stop.
- **The designer's reading.** Bugnato is the bolder one: the slides stop being a plane. Close up and from an
  angle it is plainly a field of pyramids; from straight on at door scale it reads as slides alternating
  lighter and darker, quieter than the close views. Its rear is the weaker face. Print `bugnato-proof.stl`
  first.
