# Saliscendi

A hinged screen the size of a door, built from printed lattice tiles in a 2x4 frame, that holds 6x6 slide
mounts so light comes through the film like leaded glass. It is a room divider seen from both sides, not a
door that gets slammed. *Saliscendi*: the lift-and-drop latch. Each slide goes up into a deep groove, in, and
down behind a shallow bar, the way a glass pane sits in an old cabinet door.

## Status

Modelled and sliced; nothing printed. The owner measured the mount: 70.30 mm square, 2.9 mm thick.

- `swing.py` searches every lift, depth and tilt of the slide in the cell's section. The slide goes in, and
  has to be lifted 2.1 mm before it can come out. The same holds for a mount 0.3 mm taller or 0.4 mm thicker.
- Every part is one valid solid, fits the bed and needs no supports. The roofs are the round rod holes and a
  22 mm bridge over each finger scoop.
- The scoop is cut through the lower bar and the web, so a fingernail gets under the slide's own edge, not
  only the mask's. Whether a fingertip fits well enough is for the proof to say.
- Not measured: the mount's picture window (54 mm is an estimate; it sets the mask openings), how much the
  mounts vary, how tight the keys press in, and how the film looks through frosted film in the owner's light.
- Not calculated: sag of the lattice and the load on the hinges. A full lattice is about 6.7 kg before slides.
- The door pictures in `door.png` are sketches, not compositions. The designer's review: random turns of the
  leaning masks read as jitter, and arcs do not join across the 22 mm dark bands. See *Composing it*.

**Print the two proof plates first** and try real slides in them. The full set waits on that.

## Parts to print

All PETG or PLA, viewer's face on the bed, supports off.

| File | What | Final print, each |
|---|---|---|
| `saliscendi-tile.stl` | 2 x 2 cells of lattice, 152 x 152 x 24 mm | 7 h 31 min, 121 g |
| `saliscendi-key.stl` | bow-tie that locks two tiles together from the rear | minutes |
| `saliscendi-mask-quadra.stl` | square mask, shows the whole picture; one mask per slide, any mix | 19 min, 5 g |
| `saliscendi-mask-pende-a/b/c.stl` | leaning masks, crop up to 5 mm a side; each turns four ways | 19 min, 5 g |
| `saliscendi-pane-arco.stl`, `-pane-raggio.stl` | tracery for a cell with coloured gel and no slide | 37 min, 10 g |
| `saliscendi-cieco.stl` | blind: closes a cell | 1 h, 18 g |

Two layouts, both in `door.py`:

| Layout | Slides | Tiles | Keys | Rods | Tiles alone |
|---|---|---|---|---|---|
| `finestra`: slides from top to bottom | 220 | 55 | 188 | 11 | about 413 h, 6.7 kg |
| `tela`: 8 rows of slides over a 30 x 40 in canvas | 80 | 20 | 62 | 4 | about 150 h, 2.4 kg |

Masks add about 19 minutes a slide. These are sliced figures for one piece multiplied up, not a limit.

Proof plates: `saliscendi-proof-1-lattice.stl` (a 1 x 2 tile, a 1 x 1 tile, three keys, a square mask;
4 h 33 min, 92 g) tests the slide's fit, the rod hole and the key joint. `saliscendi-proof-2-fronts.stl`
(a leaning mask, a gel pane, a blind; 1 h 43 min, 34 g) tests what goes in front of the light.

## What to check on the proof

1. A slide with a mask in front and frosted film behind goes in without force: top edge up into the groove, foot in, drop.
2. Seated, it cannot be pulled straight out, and it does not lean.
3. A fingertip in the scoop lifts mask, slide and film together by their bottom edges, never touching the film's face.
4. The two proof tiles butt together and a key presses in flush by thumb and stays in when shaken.
5. A 1/4 in rod passes through the tall tile's hole.
6. Hold a mask over a slide: does the 53.6 mm square opening show the whole picture?

## What to buy

- 1/4 in (6.35 mm) steel or aluminium rod, one per two rows: 11 lengths of 790 mm, or 4 of 792 mm over a canvas.
- Frosted film for the back of every cell, cut to 70 mm squares: drafting film (matte polyester) or a
  lighting diffusion gel. About 220 squares is 1.1 m2.
- Lighting gel in a few colours for the panes, cut to 63 mm squares.
- For `tela`: a 30 x 40 in (762 x 1016 mm) stretched canvas. Its depth was not given; up to 38 mm sits inside the frame.
- Three door hinges.

## The frame, from 2x4s

A 2x4 is 38 x 89 mm. The frame is 38 mm deep; the 24 mm lattice sits in the middle of it.

| Piece | Section, mm | `finestra`, mm | `tela`, mm | From |
|---|---|---|---|---|
| Stiles, 2 | 26 x 38 | 1799 | 1789 | one 2x4 ripped into three (one strip spare) |
| Top rail | 38 x 38 | 760 | 762 | a 2x4 ripped in two |
| Mid rail, under the slides | 38 x 38 | none | 762 | the other half |
| Bottom rail | 89 x 38 | 760 | 762 | a 2x4 as it comes |

`finestra` comes to 812 x 1799 mm (32.0 x 70.8 in), `tela` to 814 x 1789 mm (32.0 x 70.4 in). In `tela` the
canvas stands on the bottom rail and the lattice has 1 mm of air each side, because the canvas is 2 mm wider
than ten cells. Each tile is threaded on one rod through its middle rib; the rod ends sit 15 mm into a 7 mm
hole in each stile. `facts.json` lists the hole heights for both layouts. Build it lying flat: bottom rail and
one stile, then a row of five tiles on its rod, keys between them, and so on up.

## Composing it

From the designer's review of the first renders:

- Each mount hides about 8 mm of border, so the dark band between pictures is about 22 mm however thin the
  printed bars are. The drawing has to work at the scale of many cells.
- Turn each leaning mask so that facing edges in neighbouring cells lean together, and the dark bars swell
  and taper across several cells. Same three masks, no new parts.
- Use gel in a few large fields, with tracery lines aimed to carry on across the bars.
- A cell is never left open: bare light overpowers the film beside it. Use a gel pane or a blind.

## Layout

- `cell.py`: every dimension of the slide and of the opening that holds it.
- `saliscendi.py`: the tile, key, masks, panes and blind; writes the STLs, the proof plates and `facts.json`.
- `door.py`: cell counts, the frame's cut list, rod heights.
- `swing.py`: the proof that a slide goes in and stays in.
- `sheet.py`: `saliscendi.png` (the parts) and `door.png` (the door against the light, and both sections).
- `print.toml`: proof and final slicing profiles; `make slice` (repo root) applies them.

## Rebuilding

Python 3 with `numpy`, `scipy`, `trimesh`, `manifold3d`, `shapely` and `matplotlib`. Each script runs in seconds.

```bash
python3 -I saliscendi/saliscendi.py
```

```bash
python3 -I saliscendi/swing.py
```

```bash
python3 -I saliscendi/sheet.py
```
