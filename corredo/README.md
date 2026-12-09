# Corredo

A rigid case that carries the owner's small devices and cables inside a leather briefcase, every item in
its own fitted pocket, and that turns into a stand lifting a MacBook Pro 14 for use with an external
keyboard. *Corredo*: the kit one travels with.

## Status

Concept stage. Five concepts are being drawn in `concepts/`; nothing has been printed. Dimensions marked
*estimate* in `devices.json` are placeholders until the owner measures them.

## The brief

1. **Nothing floats.** Closed, the case is one rigid object. Every device and every cable is captured;
   shake it and nothing moves. An empty pocket shows what is missing.
2. **It fits the bag beside the laptop.** Saddleback Thin Front Pocket Briefcase, main compartment
   measured by the owner at 355.6 x 254 x 63.5 mm inside. With the 15.5 mm laptop in, 48 mm is left:
   closed case at most 345 x 245 x 43 mm, thinner is better, no hooks or sharp corners against leather
   or laptop.
3. **It becomes a laptop stand.** MacBook Pro 14 (312.6 x 221.2 x 15.5 mm, 1.55 kg), not carried in the
   case. In use the keyboard, trackball and charger are out on the desk, so the case is nearly empty and
   free to transform. Lift the screen as far toward eye level as the idea allows: a rear-edge lift under
   75 mm is not worth building, and the hinge line 150 mm or more up is the goal. Support the flat
   underside, leave the side intakes and the rear exhaust open, give the front a lip so it cannot slide,
   and it must not tip when the lid is opened or the screen is poked.
4. **It prints on an Ender 3 V2.** Every part within 210 x 210 x 240 mm, PETG for structure, TPU 95A
   where something grips, bends or cushions, 0.6 mm nozzle, no supports unless defended. No bought
   hardware except a 1.75 mm filament offcut as a hinge pin; magnets only as an option.

## What goes in

`devices.json` is the single source for every dimension; `kit.py` reads it.

| Item | Envelope, mm | Source |
|---|---|---|
| Anker Prime 250W 6-port charger (A2345) | 106.2 x 92.5 x 40.2 | Anker |
| Its C7 mains cord, 1.5 m | about 120 x 45 x 30 folded | estimate |
| ZSA Voyager, two halves | 140 x 145 x 16 each | ZSA |
| Voyager tenting legs, four | about 60 x 24 x 12 bundled | estimate |
| Voyager TRRS and USB-C cables | 70 dia x 15 coil | estimate |
| Trifoglio trackball, ball out | 79.2 x 82.2 x 31.4 | this repo's STLs |
| Its ball | 38.1 sphere | this repo |
| FiiO M3 Pro | 95.8 x 45.4 x 10.4 | FiiO |
| In-ear monitors, coiled | about 70 dia x 24 | estimate |
| USB-C cables, four | 70 dia x 15 coil each | estimate |

The charger is the tallest item at 40.2 mm, the ball next at 38.1 mm: the inside height is about 41 mm
unless the charger sits in a window through the lid. The trackball with its ball in
stands 52 mm and does not fit the bag, so the ball travels in its own socket.

## Layout

- `devices.json`: the gear and the bag.
- `kit.py`: printer limits, pocket cutters, device ghosts, print checks.
- `render.py`: the renderer every concept sheet uses.
- `concepts/<name>/`: one generator, its sheet and its facts per concept.

## Rebuilding

Python 3 with `numpy`, `scipy`, `trimesh`, `manifold3d` and `matplotlib`.

```bash
python3 -I concepts/<name>/<name>.py
```
