# Corredo

A rigid case that carries the owner's small devices and cables inside a leather briefcase, every item in
its own fitted pocket, and that turns into a stand lifting a MacBook Pro 14 for use with an external
keyboard. *Corredo*: the kit one travels with.

## Status

Compasso is the chosen design, in its third round, and nothing has been printed. The other four
concepts in `concepts/` are round-one studies kept for reference; the owner found Cavalletto and Guscio
too shallow. Every STL was checked to fit the bed and be watertight. Clash checks, stand angles, tipping
forces, deflections and print times are each generator's own calculation, not measurements; print times
are volume over flow, not sliced. Dimensions marked *estimate* in `devices.json` are placeholders until
the owner measures them; the cable coil sizes matter most, because the layout stacks coils two high.

**Compasso, round three** (`concepts/compasso/`): the lid folds into an A-frame whose foot drops into a
rack on the case, putting the MacBook's hinge line 191 to 215 mm up at 36, 40 or 44 degrees.

- Closed 345 x 268.4 x 43 mm, about 2.8 kg carried. It stands 14.4 mm above the 254 mm compartment the
  owner measured; that rests on the owner's statement that the bag takes the extra height.
- M3-clamped seams, four TPU nests, TPU runners, soles and skids outside, captive hold-down teeth.
- A swing handle on the up edge (`modules/maniglia/`, modelled on the owner's Toughbook CF-33), standing
  21.2 mm proud on its own land with a wave (Onda) at each end. A tracker pocket inside the case. No dongle or
  card storage: the crest shoulders that held it were cut to save print time.
- The charger cannot be plugged in where it is stowed (ports and inlet face walls). In use it stands on end in the
  empty keyboard bay, on a TPU pad in the rear corner; the mains plug leaves over the wall. Nothing rigid holds it
  upright: it tips at about 2.4 N at plug height. Open problem.
- Tipping at 44 degrees with the charger in that working position: 13.5 N back, 12.1 N forward, 8.4 N sideways.
- About 51 hours of PETG and 27 hours of TPU (sliced), 66 pieces on 11 plates (`plates.py`, which keeps 10 mm clear at the bed's front and back for the glass clips). There is no print-hour ceiling.
- Round four (`cable_nests.py`, modelled, not yet printed): wavy TPU walls for cables, the mains cord wound on two posts with a
  socket for each plug end, and three lift-out trays that fill the space up to the lid and hold down what is under them.
  The rigid parts are unchanged, so it can be tried in the silk proof case. Print test 12 first.
- Durability pass (modelled, not yet printed or drop-tested): four TPU corner bumpers on keel strips, a turn-button
  lid catch on the up edge (1 x M3x8), solid handle ramps, 1.5 mm floor fillets, corner posts, coil skin 1.8 mm.
  Open: the 1.0 mm skin over the charger (no height left), the handle links under a sideways knock,
  one catch only, nothing proud on the two 345 mm ends.
- Onda (proposal A, modelled, not printed): the two 45 degree handle ramps become 54 mm waves with no kink at either end
  (`RAMP['run']`, `ease`, `wave_y`, `ramp`), and the turn-button catch becomes a screwless PETG hook spring in the rear
  wave that snaps over a raked lip in the lid's edge (`LATCH`, `latch`, `latch_pocket`, `latch_lid_cut`). Print coupon 11 first.
- Handle links are thick-rooted (10 mm foot, 7.2 mm rib, 9 x 6 at the pin) and no longer face-symmetric: a link
  seats one way up only. A 100 N sideways knock with the bar out is an asserted check in `maniglia.py`:
  link 12.5 MPa, grip prong 13.3 MPa (now the governing part; capped by the 23.8 mm grip section). Coupon 11 tests the bumper and the latch.
- First coupon prints (2026-12-10): hinge, both seams and the tooth passed; the handle's cassette and mounting work but
  its click did not engage. The detent is redrawn as a hook spring acting in the link's plane (coupon 10 tests it alone),
  the grip has a rounded section on two parameters, and horizontal holes are round (`kit.TEARDROP_HOLES`). Results are
  logged in `concepts/compasso/tests/README.md`.
- The mushroom-stem plugs for TPU failed in print (too small for a 0.6 nozzle); the skid's dovetail passed. Runners,
  pads and soles are now one TPU keel strip (2.4 neck, 3.4 crest) pressed into an undercut channel; coupon 7 tests it.
- Open problems: the lid's hinge root is 2.1 mm over one coil stack; no phone slot fits; the handle is
  exposed on the up edge. A honeycomb laptop panel was tried and dropped: it sagged more than the solid
  one (0.97 against 0.55 mm, a beam estimate).
- After the first assembled shell (2027-01-02): nuts were hard to slide in, so every nut slot is 6.0 x 2.9 mm (was 5.7 x 2.6). The tray's
  seam screws were hard to reach with a slim driver, so they sit 29 mm up the wall (was 14; the V tongue took the lower place) and the
  corner ones moved at least 16 mm from any side wall. Measured in the model: a 28 mm wide driver now reaches 13 of the 14; the one beside
  the charger gate (y = 141.5) still has 14 mm, because the gate and the spine leave it no other place. Not yet reprinted.
- Nine test coupons, in print order, are in `concepts/compasso/tests/`.

Round-one concepts, as first drawn against a 245 mm tall envelope:

| Concept | Idea | Hinge line | Solid weight |
|---|---|---|---|
| `libro` | A book with mitred spine edges; folded back past flat it stands as a tent | 160 mm at 34 deg | about 1.1 kg |
| `cavalletto` | Two half-cases part into trestles; lid is the ramp, back wall the leg | 104 mm at 13 deg | about 1.0 kg |
| `leggio` | No hinge: sliding lids plug into the base as planks and struts | 160 mm at 31 deg | about 0.87 kg |
| `guscio` | TPU nests in a chain of PETG plates that tents on its own floor | 136 mm at 26 deg | about 0.64 kg |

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
   where something grips, bends or cushions, 0.6 mm nozzle, no supports unless defended. Hardware the
   owner has: M3 socket-head cap screws in 6, 8, 10, 12 mm (20 each), 20 mm (40), 25 and 30 mm (15 each), 150 M3
   nuts, flat and lock washers; and 1.75 mm filament offcuts for hinge pins.
   Magnets only as an option.

## What goes in

`devices.json` is the single source for every dimension; `kit.py` reads it.

| Item | Envelope, mm | Source |
|---|---|---|
| Anker Prime 250W 6-port charger (A2345) | 106.2 x 92.5 x 40.2 | Anker |
| Its C7 mains cord, 3.5 m, right-angle C7 end | 3.8 x 6.9 flat braid; C7 end 45.5 x 35.2 x 11.8 | owner, calipers; wall plug scaled from a photo |
| ZSA Voyager (wired), two halves | 140 x 145 x 17 each; 34 stacked face to face | ZSA footprint, owner's stack height |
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
- `modules/<name>/`: a reusable mechanism with a documented interface, importable or runnable alone.

## Rebuilding

Python 3 with `numpy`, `scipy`, `trimesh`, `manifold3d` and `matplotlib`.

```bash
python3 -I concepts/<name>/<name>.py
```

Print settings for every Corredo part are in `print.toml`; `make slice` (repo root) applies them.
