# Rami: branches of the door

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
