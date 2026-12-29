# Saliscendi

> **Change of plan, 2026-12-29.** The owner bought a 32 x 80 in hollow-core door instead of building the frame,
> and dropped the canvases. The tile panel now goes in a window cut through that door: a frame of two 1x2 sides
> (903 mm) and two 2x2 rails (608 mm) holding 20 Specchio tiles (4 wide, 5 high, 80 slides) on five dowels of
> 632 mm, in a window 650 x 906 mm, held by lattice strip screwed to the frame on both faces. Dowel holes in
> the frame sides at 122, 287, 452, 617 and 782 mm from the frame's bottom. Worked by hand, not yet in
> `door.py`; the drawings, `instructions.png` and `SHOPPING.md` below still show the built frame with canvases.
> The slab is a Steves & Sons flush hollow-core unfinished hardwood door, model N62FHFADAC99; its listing,
> pasted by the owner, gives the actual size as 1-3/8 x 32 x 80 in. Not measured: the width of its solid edges.
> The opening also measured 32 in wide, so the slab needs trimming or the opening re-measuring.


A hinged screen the size of a door: printed lattice tiles that hold 6x6 slide mounts above a 30 x 40 in painted
canvas, in a frame of stock lumber. Light comes through the film like leaded glass. It is a room divider on
door hinges, seen from both sides and never slammed. *Saliscendi*: the lift-and-drop latch. Each slide goes up
into a deep groove, in, and down behind a shallow bar, the way a glass pane sits in an old cabinet door.

## Status

**The owner chose the Specchio tile (no masks) for the door**; see its section below. The masked tile and its
parts stay in the folder. The proof plate is printed; the tiles are not. The owner measured the mount: 70.30 mm square, 2.9 mm thick.

- `swing.py` searches every lift, depth and tilt of the slide in the cell's section. The slide goes in, and
  has to be lifted 2.1 mm before it can come out. The same holds for a mount 0.3 mm taller or 0.4 mm thicker.
- Every part is one valid solid, fits the bed and needs no supports. The roofs are the round rod holes and a
  22 mm bridge over each finger scoop.
- The scoop is cut through the lower bar and the web, so a fingernail gets under the slide's own edge, not
  only the mask's. Whether a fingertip fits well enough is for the proof to say.
- Nothing stands behind the film: no diffuser, so both faces show the picture. From the rear the mount's
  back is seen through a 66 x 61 mm bevelled opening.
- **Not measured, and needed before the stiles are drilled:** the heights of the two hinge cutouts. The owner measured the opening: 32 in (813 mm) wide and 83 in (2108 mm) tall. With Specchio the door is 800 x 2096.5 mm (31.5 x 82.5 in), ten rows of slides,
  which leaves 12.8 mm to share between the two sides and 11.7 mm between the head and the floor.
  The top rod hole is 1887 mm up, near where a top hinge usually sits.
- Not measured: the mount's picture window (54 mm is an estimate; it sets the mask openings), how much the
  mounts vary, and how tight the keys press in.
- Two canvases stand back to back, so each face shows a painting (the owner's choice). Their 3/4 in depth is
  assumed, not measured.
- Not calculated: sag of the lattice and the load on the hinges. The Specchio lattice is about 1.7 kg before slides.
- A hinge screw and a rod hole at the same height would meet inside the 19 mm stile. Rod heights are in
  `facts.json`; check them against the hinge cutouts once those are measured.

**Proof passed.** On 2026-12-29 the owner printed `specchio-proof.stl` in silk PLA: "it actually works pretty
well. Feels nice and solid." Not yet tried: a proof in wood-fill PLA, which is more brittle.

## Parts to print

Viewer's face on the bed, supports off. `SHOPPING.md` says which filament and how much.

| File | What | For the door | Final print, each (PETG) |
|---|---|---|---|
| `saliscendi-tile.stl` | 2 x 2 cells of lattice, 152 x 152 x 20 mm | 20 | 4 h 37 min, 96 g |
| `saliscendi-key.stl` | bow-tie that locks two tiles together from the rear | 62 | 3 min |
| `saliscendi-mask-quadra.stl` | square mask, shows the whole picture | one mask per slide, any mix: 80 | 19 min, 5 g |
| `saliscendi-mask-pende-a/b/c.stl` | leaning masks, crop up to 5 mm a side; each turns four ways | | 19 min, 5 g |
| `saliscendi-pane-arco.stl`, `-pane-raggio.stl` | tracery for a cell with coloured gel and no slide | optional | 37 min, 10 g |
| `saliscendi-cieco.stl` | blind: closes a cell | optional | 1 h, 18 g |

For the masked tile: tiles are about 116 hours and 2.4 kg; masks about 32 hours and 0.5 kg. These are sliced figures for one piece
multiplied up, not a limit.

Proof plates: `saliscendi-proof-1-lattice.stl` (a 1 x 2 tile, a 1 x 1 tile, three keys, a square mask;
3 h 45 min, 73 g) tests the slide's fit, the rod hole and the key joint. `saliscendi-proof-2-fronts.stl`
(a leaning mask, a gel pane, a blind; 1 h 43 min, 34 g) tests what goes in front of the film.

## What to check on the proof

1. A slide with a mask in front goes in without force: top edge up into the groove, foot in, drop.
2. Seated, it cannot be pulled straight out, and it does not lean.
3. A fingertip in the scoop lifts mask and slide together by their bottom edges, never touching the film's face.
4. The two proof tiles butt together and a key presses in flush by thumb and stays in when shaken.
5. A 1/4 in rod passes through the tall tile's hole.
6. Hold a mask over a slide: does the 53.6 mm square opening show the whole picture?
7. Turn it round: is the rear face good enough to live with?

## The frame: stock lumber, crosscuts only

No ripping. The frame is 38 mm deep; the 20 mm lattice sits in the middle of that, 9 mm back from each face.

| Piece | Stock | Section, mm | Length, mm |
|---|---|---|---|
| Stiles, 2 | 1x2 on edge | 19 x 38 | 2096.5 (Specchio) |
| Top rail | 2x2 | 38 x 38 | 762 |
| Mid rail, under the slides | 2x2 | 38 x 38 | 762 |
| Bottom rail, 2 stacked | 2x4 on edge | 89 x 38 each | 762 |
| Rods, 5 | 1/4 in hardwood dowel | | 786 |

- Two screws through the stile into each rail end, with glue. Drill the stile first.
- The rods are hardwood dowels (the owner's choice: nobody leans on this door). Steel of the same diameter
  fits the same holes and is about twenty times stiffer.
- Each row of tiles is threaded on one rod through its middle rib. Rod holes in the stiles: 7 mm, 12 mm deep,
  19 mm behind the front face, at 1316, 1481, 1646, 1811 and 1976 mm from the door's bottom (Specchio).
- The canvases are 2 mm wider than ten cells, so the lattice has 1 mm of air each side.
- The stile is only 19 mm thick where the hinge screws go in. Use the 3/4 in screws, and a hardwood 1x2 on
  the hinge side.
- Build it face down: bottom rail, hinge stile, canvases, mid rail; then a row of five tiles on its rod, keys
  pressed in between, and so on up; then the top rail and the second stile. `instructions.png` shows the steps.

`door.py` also holds `finestra`, the layout with slides from top to bottom (220 slides, 55 tiles).

## Specchio: the version without masks

`specchio.py` is a second tile for the same frame and the same rods. The bare slide stands in the middle of a
12 mm lattice and shows on both faces. No masks, no keys. Modelled and sliced; nothing printed.

| | Saliscendi (masked) | Specchio |
|---|---|---|
| Printed parts for the door | 25 tiles, 80 keys, 100 masks | 25 tiles |
| Tile | 152 x 152 x 20 mm, 4 h 37 min, 96 g | 152 x 166.5 x 12 mm, 3 h 20 min, 70 g |
| Whole door | about 152 h, 2.9 kg | about 84 h, 1.7 kg |
| Row pitch | 76 mm | 82.5 mm |
| Door | 800 x 2030 mm (79.9 in) | 800 x 2096.5 mm (82.5 in) |
| What frames the picture | the mask's opening | the mount's own border |

- The two faces are close, not mirrors. The front prints on the bed, so its bars are square: one above the
  slide, one below. At the rear anything that overlaps the slide must grow at 45 degrees, so the rear has a
  sloped bar above and a 1.5 mm flare at each side, and no bar below. The front shows 71.0 x 66.3 mm of each
  mount, the rear 68.0 x 68.3 mm.
- The rod runs inside the web the slides stand on, in the middle of the lattice's depth and of the stile's.
  That web is 9.5 mm thick to hold it, which is why the rows are 82.5 mm apart.
- A ridge under each tile sits in a groove on top of the tile below, so rows cannot hinge on their rods.
  The bottom row's ridge stands on the mid rail.
- `swing.py specchio` runs the same search: the slide goes in and needs 2.1 mm of lift to come out.
- A fingernail notch under each slide's foot is cut from the front only. It reaches 0.5 mm below the foot, and the
  rod sits 0.25 mm low in its web, so 1.05 mm of plastic stands on each side of the rod hole.
- Not designed yet: a gel pane or blind for a cell with no slide.
- `instructions.png` shows this tile. The rod holes are at 1316, 1481, 1646, 1811 and 1976 mm from the door's
  bottom, 19 mm behind the front face (`specchio-facts.json`).
- The stiles are 2096.5 mm: cut them from 8 ft boards.
- The bottom rail is two 2x4s stacked, 178 mm in all. The second one is what takes the door from 79 in to
  the 83 in opening without a new printed part. A single row of slides more (82.5 mm) would also fit, with
  18 mm of gap, but it needs a one-row tile that no rod passes through.
- `assembly.png` and `door.png` still show the masked tile.
- `specchio-proof.stl` (a 1 x 2 tile and a 1 x 1 tile; 2 h 29 min, 50 g) tests the slide's fit, the rod hole
  and the ridge in its groove.

## Branches

`striscia/` is a side study of a door top that takes whole strips of 120 film: see `striscia/README.md`.
Untried; it does not replace this door.
: `rami/`

Side designs by the designer, kept as a record: the owner tried them and went back to Specchio. See
`rami/README.md`.

## Print speed

The tile was reworked for print time on 2026-12-26. Each row is one PETG slice of the whole tile.

| Step | Time | Filament | Kept |
|---|---|---|---|
| Start: 24 mm deep, 15 mm ribs, 0.2 mm layers | 7 h 35 min | 122 g | |
| 20 mm deep: the rod moved as far forward as its rib allows | 6 h 15 min | 98 g | yes |
| Upright ribs 15 to 10 mm (rear opening 66 mm wide), smaller keys | 5 h 57 min | 94 g | yes |
| Front bars 3.0 to 2.4 mm | 6 h 01 min | 96 g | no: slower, the rear grows to fill the depth |
| Level ribs 15 to 12 mm | 5 h 48 min | 90 g | no: 10 minutes for a 1.3 mm wall beside the key |
| 0.3 mm layers, 3 walls | 4 h 37 min | 96 g | yes, in `print.toml` |
| 0.3 mm layers, 2 walls, 10 % infill | 4 h 11 min | 84 g | no: ribs stop being solid |

Not done, because it changes the hardware: a 3/16 in rod in place of 1/4 in lets the tile be 17.6 mm deep,
4 h 02 min and 82 g. The rod would be about three times less stiff. Masks at 0.3 mm layers would take 14
minutes each, not 19; they are left at 0.2 mm for the bevel beside the film.

## Composing it

From the designer's review of the first renders:

- Each mount hides about 8 mm of border, so the dark band between pictures is about 22 mm however thin the
  printed bars are. The drawing has to work at the scale of many cells.
- Turn each leaning mask so that facing edges in neighbouring cells lean together, and the dark bars swell
  and taper across several cells. Same three masks, no new parts.
- Use gel in a few large fields, with tracery lines aimed to carry on across the bars.
- A cell left open lets bare light overpower the film beside it. Use a gel pane or a blind.

## Layout

- `cell.py`: every dimension of the slide and of the opening that holds it.
- `saliscendi.py`: the tile, key, masks, panes and blind; writes the STLs, the proof plates and `facts.json`.
- `door.py`: cell counts, the frame's cut list, rod holes, the hinge cutouts.
- `swing.py`: the proof that a slide goes in and stays in, for either tile.
- `specchio.py`: the tile without masks; writes `specchio-*.stl`, `specchio.png` and `specchio-facts.json`.
- `sheet.py`: `saliscendi.png` (the parts) and `door.png` (both layouts against the light, and both sections).
- `assembly.py`: `assembly.png`, the door in 3D as it is built and as it stands.
- `instructions.py`: `instructions.png`, the assembly as numbered line drawings. Start there to build it.
- `print.toml`: proof and final slicing profiles; `make slice` (repo root) applies them.
- `SHOPPING.md`: what to buy, and what is bought.

## Rebuilding

Python 3 with `numpy`, `scipy`, `trimesh`, `manifold3d`, `shapely` and `matplotlib`.

```bash
python3 -I saliscendi/saliscendi.py
```

```bash
python3 -I saliscendi/swing.py
```

```bash
python3 -I saliscendi/sheet.py
```

```bash
python3 -I saliscendi/assembly.py
```

```bash
python3 -I saliscendi/instructions.py
```

The last two take about a minute each; the others take seconds.
