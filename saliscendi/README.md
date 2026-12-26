# Saliscendi

A hinged screen the size of a door: printed lattice tiles that hold 6x6 slide mounts above a 30 x 40 in painted
canvas, in a frame of stock lumber. Light comes through the film like leaded glass. It is a room divider on
door hinges, seen from both sides and never slammed. *Saliscendi*: the lift-and-drop latch. Each slide goes up
into a deep groove, in, and down behind a shallow bar, the way a glass pane sits in an old cabinet door.

## Status

Modelled and sliced; nothing printed. The owner measured the mount: 70.30 mm square, 2.9 mm thick.

- `swing.py` searches every lift, depth and tilt of the slide in the cell's section. The slide goes in, and
  has to be lifted 2.1 mm before it can come out. The same holds for a mount 0.3 mm taller or 0.4 mm thicker.
- Every part is one valid solid, fits the bed and needs no supports. The roofs are the round rod holes and a
  22 mm bridge over each finger scoop.
- The scoop is cut through the lower bar and the web, so a fingernail gets under the slide's own edge, not
  only the mask's. Whether a fingertip fits well enough is for the proof to say.
- Nothing stands behind the film: no diffuser, so both faces show the picture. From the rear the mount's
  back is seen through a 61 mm bevelled opening.
- **Not measured, and needed before the frame is cut:** the door opening's width and height, and the heights
  of the two hinge cutouts. The door is drawn 800 x 1789 mm (31.5 x 70.4 in). If the opening is a standard
  80 in, the top hinge cutout may sit above this door's top.
- Not measured: the mount's picture window (54 mm is an estimate; it sets the mask openings), how much the
  mounts vary, and how tight the keys press in.
- Assumed: two canvases, each 3/4 in deep, back to back, so each face shows a painting. The owner asked for
  one canvas; one leaves stretcher bars showing on the rear face.
- Not calculated: sag of the lattice and the load on the hinges. The lattice is about 2.4 kg before slides.
- A hinge screw and a rod hole at the same height would meet inside the 19 mm stile. Rod heights are in
  `facts.json`; check them against the hinge cutouts once those are measured.

**Print the two proof plates first** and try real slides in them. The full set waits on that.

## Parts to print

Viewer's face on the bed, supports off. `SHOPPING.md` says which filament and how much.

| File | What | For the door | Final print, each (PETG) |
|---|---|---|---|
| `saliscendi-tile.stl` | 2 x 2 cells of lattice, 152 x 152 x 24 mm | 20 | about 7.5 h, 122 g |
| `saliscendi-key.stl` | bow-tie that locks two tiles together from the rear | 62 | 4 min |
| `saliscendi-mask-quadra.stl` | square mask, shows the whole picture | one mask per slide, any mix: 80 | 19 min, 5 g |
| `saliscendi-mask-pende-a/b/c.stl` | leaning masks, crop up to 5 mm a side; each turns four ways | | 19 min, 5 g |
| `saliscendi-pane-arco.stl`, `-pane-raggio.stl` | tracery for a cell with coloured gel and no slide | optional | 37 min, 10 g |
| `saliscendi-cieco.stl` | blind: closes a cell | optional | 1 h, 18 g |

Tiles are about 150 hours and 2.4 kg; masks about 25 hours and 0.4 kg. These are sliced figures for one piece
multiplied up, not a limit.

Proof plates: `saliscendi-proof-1-lattice.stl` (a 1 x 2 tile, a 1 x 1 tile, three keys, a square mask;
4 h 35 min, 92 g) tests the slide's fit, the rod hole and the key joint. `saliscendi-proof-2-fronts.stl`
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

No ripping. The frame is 38 mm deep; the 24 mm lattice sits in the middle of that, 7 mm back from each face.

| Piece | Stock | Section, mm | Length, mm |
|---|---|---|---|
| Stiles, 2 | 1x2 on edge | 19 x 38 | 1789 |
| Top rail | 2x2 | 38 x 38 | 762 |
| Mid rail, under the slides | 2x2 | 38 x 38 | 762 |
| Bottom rail | 2x4 on edge | 89 x 38 | 762 |
| Rods, 4 | 1/4 in steel | | 786 |

- Two screws through the stile into each rail end, with glue. Drill the stile first.
- Each row of tiles is threaded on one rod through its middle rib. Rod holes in the stiles: 7 mm, 12 mm deep,
  25.5 mm behind the front face, at 1217.7, 1369.7, 1521.7 and 1673.7 mm from the door's bottom.
- The canvases are 2 mm wider than ten cells, so the lattice has 1 mm of air each side.
- The stile is only 19 mm thick where the hinge screws go in. Use the 3/4 in screws, and a hardwood 1x2 on
  the hinge side.
- Build it face down: bottom rail, hinge stile, canvases, mid rail; then a row of five tiles on its rod, keys
  pressed in between, and so on up; then the top rail and the second stile. `assembly.png` shows the steps.

`door.py` also holds `finestra`, the layout with slides from top to bottom (220 slides, 55 tiles).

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
- `swing.py`: the proof that a slide goes in and stays in.
- `sheet.py`: `saliscendi.png` (the parts) and `door.png` (both layouts against the light, and both sections).
- `assembly.py`: `assembly.png`, the door in 3D as it is built and as it stands.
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

The last one takes about a minute; the others take seconds.
