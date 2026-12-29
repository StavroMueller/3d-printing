# Tortile in a persiana: seven strips in a hollow-core door (UNTRIED)

**Nothing here has been tried.** Nobody has given a strip of 120 film a half-twist over 755 mm and looked at
what it does, and no part has been printed. A half-twist is not a shape flat film takes without strain: drawn
as the ideal twist its edges are 1.1 % longer than its centre line, and held with half a newton the film must
wrinkle or facet somewhere. The owner's judgement (2026-12-29) is that their film "will not crease or keep the
twist", and the twist goes ahead on that; `../presa/PROVA.md` (one dead roll, no printing) has not been reported
as run. If the twist disappoints, the same parts hang every strip flat; that door is drawn beside the twisted one.

My film, cradles and spools; Tobias Renko's combs and leader grip (`../presa/`); Amara Okafor-Lindqvist's fins
(`../luce/`). The door, window, frame and zone are in `../porta.py`, which all three read.
Run `python3 -I -B saliscendi/striscia/curva/curva.py` for every figure below and for `curva.png`.

## What it is

A window 636 x 906 mm is cut through a 32 x 80 in. hollow-core slab, 88.5 mm from each side edge and 100 mm
below the top edge. A frame of two 1x2 sides and two 2x2 rails (632 x 902.5 outside, 38 deep, so 1.5 proud of
each face of the 35 mm door) sits in it, held by 1/4 x 1-3/8 in. lattice screwed to the frame on both faces and
lapping 14 mm onto the door. Inside the frame, 594 x 826.5, seven whole strips hang 84 mm apart, each in its own
bay between six printed fins. A strip runs from a spool hanging under the top rail to a spool floating above
the bottom rail. The inner five turn half a turn on the way down; the outer two only lean 11 degrees, because
no fin stands between them and the frame. The fins are 69 deep: 17 proud of the door's face, 2.6 beyond the
film, which stands 14.4 proud where it is edge-on.

**Why the window is 100 below the top and not 300.** A knob's bore reaches 87 mm in from the door's edge and the
window starts at 88.5, so a knob cannot sit beside the window; it has to be below the trim. At 100 a knob's centre
can be up to 979 mm above the door's bottom edge (a usual 36 in. is 914); at 300 it would have to be under 779.
It also puts the middle of the film 1479 mm above the bottom edge instead of 1279. Measure the strike hole in the
jamb before cutting: `WINDOW_TOP` in `porta.py` is one number.

## Parts

| Count | STL | Owner | What it is |
|---|---|---|---|
| 14 | `curva-culla.stl` | Ines | cradle: a bar 76.6 x 14 x 4 with two cheeks; the same print top and bottom |
| 14 | `curva-rocchetto.stl` | Ines | spool: Tobias's core, hood and ramp on a disc, a printed journal, a bore for the bolt |
| 14 | `presa-rullo.stl` | Tobias | loose roller that locks the leader under the hood |
| 2 | `presa-pettine84-piede-capo.stl` | Tobias | bottom rail comb, end: one as printed, one mirrored in the slicer |
| 1 | `presa-pettine84-piede-centro.stl` | Tobias | bottom rail comb, middle |
| 2 | `presa-pettine84-testa-capo.stl` | Tobias | top rail comb, end: one as printed, one mirrored |
| 1 | `presa-pettine84-testa-centro.stl` | Tobias | top rail comb, middle |
| 24 | `pinna-mezzo.stl` | Amara | fin segment |
| 6 | `pinna-capo.stl` | Amara | fin head segment |

78 printed pieces from 9 STLs. Each comb segment is 198 mm long. Holds 7 rolls (84 frames).

Bought: 14 hex bolts 3/8 in.-16 x 2-1/2 in. (plain steel, one in each spool); 26 small wood screws into the
rails (12 through the combs, 14 through a cradle and its comb); 8 long screws for the frame's corners; about 36
small screws through the trim into the frame; glue for 24 fin laps.

## Wood, crosscuts only

| Count | Length | Stock | For |
|---|---|---|---|
| 2 | 902.5 mm (35.53 in.) | 1x2 (19 x 38) | frame sides |
| 2 | 594 mm (23.39 in.) | 2x2 (38 x 38) | frame rails, between the sides |
| 4 | 664 mm (26.14 in.) | 1/4 x 1-3/8 in. lattice | trim, top and bottom, both faces |
| 4 | 864 mm (34.02 in.) | 1/4 x 1-3/8 in. lattice | trim, sides, between those, both faces |

One 8 ft 1x2, one 8 ft 2x2, three 8 ft lengths of lattice (6112 mm: two lengths give 864 + 864 + 664 each, the
third the other two 664s).

## The test parts, redone before any printing (2026-12-29)

- **Cradle: the working shape is unchanged; the print now carries two ties to snip out.** The lip between each
  hook and the mouth hangs from the top of its cheek, so its first layer (z 42.2 and 42.6 on the bed) was laid in
  mid-air: `check_part` cannot see that, the slicer can, and `floating_islands()` in `curva.py` now tests for it.
  It cannot be drawn away: the lip is what a hanging journal must be lifted over, so it points down on the bed, and
  turned over it is the float's lip that points down instead. The bolt's head (5.95 in a 6.3 cheek) leaves no room
  to hold the lip from the cheek's outer face either. So `curva-culla.stl` (`cradle_print()`) has a tie under each
  lip, standing on the mouth's floor: 2.4 mm long at the foot, 0.8 mm at the lip, as wide as its cheek, 16.9 mm
  tall. **Snip both out with flush cutters, at the lip and at the floor, and pare the stubs, before a spool goes
  in**; the mouth is blocked until then. Every seat and lift-out check uses `cradle()`, without them. One print for both rails is still right: it halves the distinct parts and
  the test plate, and its cost (the upper spool hangs 8 mm lower) no longer matters now that a spool takes any
  strip from 772 to 884 mm.
- **Spool: changed.** (1) Nothing is printed over air: the channel under the hood is open at the top and the
  journal grows out of the round core at 45 degrees; overhang 24 mm2 before, 0 now, so no floating part.
  (2) The hood's outer face is one arc of 12.4 mm and a ramp with a 7.0 mm rounding fills the back down to the
  core, so the spare of a long strip winds on up the ramp and over the hood: 790 to 850 mm strips, tightest bend
  6.99 mm measured on the printed section (was: strips over 823 mm lay leader over a square edge). (3) The hood
  stands on that ramp along its whole length instead of on a flange at each end. (4) It stands on a 23 mm disc
  instead of a 17 x 19 foot. It is 5 g heavier in print: 0.56 N with its bolt, which helps the swing.
  Lost: the tail slot. A leader's end now stops against the ramp, 3.5 mm past the roller.
- **Roller: unchanged.** It already has a 1 mm flat. A wider flat would stop it rolling: it tips off a flat only
  while half the flat's width is under friction times diameter, about 0.5 mm at the friction Tobias assumes, and
  a roller that slides is not drawn into the wedge. It is the weakest print on the plate and stays so.

`../prova.py` still builds the plate (two cradles, two spools, three rollers) from these STLs.

## Light (Amara's `pinna.shares`)

| | 0 | 15 | 30 | 45 degrees off square |
|---|---|---|---|---|
| half-twist: film | 53.7 % | 54.3 % | 51.2 % | 43.0 % |
| half-twist: bare daylight | 41.3 % | 20.8 % | 8.2 % | 1.9 % |
| hung flat: film | 72.2 % | 71.0 % | 61.3 % | 46.0 % |
| hung flat: bare daylight | 22.7 % | 4.9 % | 1.4 % | 0.6 % |

Plain fins are built. Amara's leaf would bring square-on bare daylight to 29.9 %; it is unfinished and not built.

## Loading one strip (7 operations; fingers on leader and spools only)

1. Push the leader's end under the hood of a spool until it stops; drop a roller in behind it; a tug locks it.
2. Wind any spare onto the spool. 3. Hang that spool in the top cradle.
4. Tail under the hood of a second spool, roller in. 5. Wind on until it reaches the lower cradle.
6. Half a turn about the strip (or none, for a flat strip).
7. In through the cheeks' mouth and let it down; it floats.

## Unproven or wrong, plainly

- **The twist itself.** Not tried. Everything twisted in the picture is an ideal shape.
- **The frame is loose in the window as specified.** The trim sits on a frame that is 1.5 proud, so it stands
  1.5 off the door's skin on both faces: until that gap is packed (felt, weatherstrip, a bead of caulk) the frame
  can move 1.5 mm through the door and 2 mm in its plane, and it rests on the cut edges of two thin skins.
- **The latch.** The window's height is set by an assumed knob (2-3/8 in. backset, 66 mm rose) and an unmeasured
  strike hole. The slab's solid edge (about 25 mm) and skin thickness are typical figures, not measured.
- **The swing.** With 0.56 N, Tobias's model puts the sideways belly of the strip furthest from the hinge
  between 1.6 mm (film stiff in its own plane) and 6.8 mm (film as limp as string) when the door is thrown a
  quarter turn in one second. Clearance to a fin is 6.7 mm for strips that leave the cores (up to about 815 mm)
  and falls to 5.4 mm for the longest, which leave from the hood. It clears for certain only at a gentler swing
  (two seconds: up to 1.7 mm).
- **The comb joints fall under the third and fifth cradles**, between a cradle's screw and its outer pegs. Three
  198 mm segments a rail leave no other place. Those two cradles line the segments up; if two segments are
  screwed down out of line by more than the pegs' 0.15 mm clearance, the cradle will not drop in.
- **The grip**, never printed: pull-out about 3.5 N by Tobias's sum (made for the old hood; the new one is
  stiffer), the roller's lock and release, and whether a roller stays put while a spool is handled: it is trapped
  under a corner of the journal only once it has rolled home, and the channel is open at the top.
- **Seating steps** are 7.6 mm of film per 60 degrees on the core and the rounding but 13.2 mm on the hood's
  arc; only strips over 848 mm get that far, and for them the 9.5 mm float may not find a seat without unequal
  winding on the two spools.
- **Bolt weight** is computed from its size, not weighed. The bore's last 12 mm is 8.9 mm so the bolt cuts its
  own thread in the plastic; that fit is a guess until one is printed.
- **Depth.** Printed parts reach 18.63 of the frame's 19.0: inside the frame, 1.1 proud of the door's face,
  behind the 6.35 mm trim.
- **Flat-hung strips** lean up to 11 degrees, because the spools sit at 11 or 5.5 degrees.
- **Frame numbers** assume twelve evenly spaced frames. Four of each twisted strip's twelve are under half width
  square on (frames 4 to 8, which four depends on the strip): that is the cost of the twist.
- `../capo/` (the lead's probes), `../presa/presa.py` and `../luce/luce.py` are the nine-strip record and were
  not reworked; `parti.layout_63()` (Persiana) is still built for the old 762 mm zone and says so.
