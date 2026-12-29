# Tortile in a persiana: the merged top (UNTRIED)

**Nothing here has been tried.** Nobody has given a strip of 120 film a half-twist over 755 mm and
looked at what it does, and no part has been printed. A half-twist is not a shape flat film can take
without strain: drawn as the ideal twist its edges are up to 1.1 % longer than its centre line, and
held that way with almost no pull the film must wrinkle or facet somewhere. Whether that is a soft,
harmless ripple or a crease is the first thing to find out, with one dead roll and no printing
(`../presa/PROVA.md`). The picture draws the ideal twist because that is all a script can draw.
If the twist fails, the same parts hang every strip flat; that door is drawn beside the twisted one.

This is the lead's merged design (`../capo/REVIEW.md`): my film, cradles and spools; Tobias Renko's
combs and leader grip (`../presa/`); Amara Okafor-Lindqvist's fins (`../luce/`).
Run `python3 -I -B saliscendi/striscia/curva/curva.py` for every figure below and for `curva.png`.

## What it is

Nine whole strips hang side by side in the 762 x 826.5 mm top of the door, 84 mm apart, each in its
own bay between eight printed fins. A strip runs from a spool hanging under the top rail to a spool
floating above the mid rail. The inner seven turn half a turn on the way down, so each face of the
door sees the front of a strip at one end and its back at the other; the outer two lean 11 degrees.
The fins (69 mm deep, 15.5 mm proud of each face) are what stop a hand or shoulder from reaching
film that itself stands 12.9 mm proud where it is edge-on.

## Parts of the whole top

| Count | STL | Owner | What it is |
|---|---|---|---|
| 18 | `curva-culla.stl` | Ines | cradle: a bar 76.6 x 14 x 4 with two cheeks; the same print top and bottom |
| 18 | `curva-rocchetto.stl` | Ines | spool: Tobias's core and hood, a printed hexagon journal, a bore for the bolt |
| 18 | `presa-rullo.stl` | Tobias | loose roller that locks the leader under the hood |
| 10 | comb segments, 8 shapes | Tobias | 4 mm plates on both rails: pegs for cradles, stubs (mid rail) and forks (top rail) for fins |
| 32 | `pinna-mezzo.stl` | Amara | fin segment |
| 8 | `pinna-capo.stl` | Amara | fin head segment, waisted to the frame's depth near the top |

104 printed pieces from 13 STLs. Bought: 18 hex bolts 3/8 in.-16 x 2-1/2 in. (plain steel; one in
each spool), 38 wood screws (20 through the combs, 18 through a cradle and its comb), glue for 32
fin laps. No lumber, no saw cuts. `curva-proof.stl` is one cradle and one spool on a plate.

Tobias's comb STLs on disk were exported with my round 1 angles (17, 8.5, 12). The angles are now
11 and 5.5 (`curva.comb_angles()`, printed by the script); his `TOP_ANGLES` and `BOTTOM_ANGLES`
need those values and a re-export. My assembly and checks build the combs from his module with the
new angles, so the picture and clash figures are for the right combs.

## What changed from round 1, by the lead's item

1. Zone from `door.facts`: 826.5. The span between cores is 755.25, not 765.5: the two combs take
   8.0, the upper spool hangs 38.5 below its comb (one cradle print has both the hook and the
   float), and the lower spool floats 20 to 29.5 above its comb.
2. Fins and combs are in the assembly, the clash checks and the picture. Everything against
   everything is 0.000; film to fin face is 6.7 mm at its least, printed per strip.
3. The lower spool floats. Its journals ride in vertical slots: 9.5 mm of travel (5 + 3.8 for the
   60 degree seating steps + 0.7), 0.4 mm of sideways play, cannot turn (hexagon in a slot), cannot
   leave without being lifted 14 mm to the mouth. It weighs about 0.51 N: an 11 g print and a 41 g
   steel bolt, which is also its axle and one journal. No filament matters to the weight.
4. No slit. The leader goes under Tobias's hood on a 7.0 mm core and a loose roller locks it. Dial
   angle came down from 17 to 11 degrees so the hood stays inside the frame (18.44 of 19.0).
5. Title, first paragraph and picture say untried; the flat-hung door is drawn, both faces.
6. The cradle's angle is printed into the comb (four pegs); one screw holds it. The disc, arc slot
   and second screw are gone. Fitting a cradle is 2 operations where it was 4.
7. Square on and at 15, 30, 45 degrees, with fins: see below.
8. Four of each twisted strip's twelve frames are under half width square on (frames 4 to 9,
   which four depends on the strip); the sheet says so and that they are read from the side.
9. The 42 mm2 neck, the 1.5 mm lip and the foot disc are gone. Smallest printed section across
   layer lines that carries load: the core round the bolt, 77 mm2, and it carries almost nothing
   because the steel bolt runs through it. Lifting a spool by its printed journal: 0.05 N/mm2.

## Light (Amara's `pinna.shares`)

| | 0 | 15 | 30 | 45 degrees off square |
|---|---|---|---|---|
| half-twist: film | 52.2 % | 52.9 % | 50.0 % | 42.1 % |
| half-twist: bare daylight | 42.6 % | 21.6 % | 8.5 % | 1.9 % |
| hung flat: film | 72.2 % | 70.9 % | 61.0 % | 45.3 % |
| hung flat: bare daylight | 22.6 % | 4.5 % | 1.2 % | 0.5 % |

Plain fins are built. Amara's leaf (a 3 mm blade across each gap) would bring square-on bare
daylight from 42.6 % to 30.2 %; it is unfinished and is not in the assembly or the picture.

## Loading one strip (7 operations; fingers on leader and spools only)

1. Push the leader's end 8 mm under the hood of a spool; a tug locks it.
2. Wind any spare onto the core. 3. Hang that spool in the top cradle.
4. Tail under the hood of a second spool. 5. Wind until it reaches the lower cradle.
6. Half a turn about the strip (or none, for a flat strip).
7. In through the cheeks' mouth and let it down; it floats.

## Unproven, plainly

- **The twist itself.** Not tried. Everything twisted in the picture is an ideal shape.
- **The swing.** With 0.51 N, Tobias's model puts the sideways belly between 1.9 mm (film stiff in
  its own plane) and 8.2 mm (film as limp as string) when the door is thrown a quarter turn in one
  second; the clearance to a fin is 6.7 mm. So it clears only if the film keeps some of its
  stiffness, which a 61 mm wide strip should but which nobody has measured twisted. Opened in two
  seconds it is 0.5 to 2.1 mm. A heavier spool would settle it; a 7.0 mm core has no room for more
  steel than this bolt, and the weight is all the pull the film ever gets.
- **Long rolls.** A bare core takes 201 degrees of film before the leaving film meets the back of
  the hood, which covers strips up to about 823 mm. An 850 mm strip needs 310 degrees a spool, so
  its leader lies over the hood; I estimate a 20 mm bend there, not a printed radius. Leader only.
- **The grip**, Tobias's: pull-out about 3.5 N by his sum, never printed; so is the roller's release.
- **Emulsion against fins**: 0.000 by geometry, and the belly figures above are the margin.
- **Bolt weight** is computed from its size, not weighed. The bore's last 12 mm is 8.9 mm so the
  bolt cuts its own thread in the plastic; that fit is a guess until one is printed.
- **Spool overhang**: 24 mm2 flagged, all of it in Tobias's hood as he drew it; mine adds none.
- **Flat-hung strips** are not quite flat: the film leaves the core 7 mm off the spool's axis and
  the spools sit at 11 or 5.5 degrees, so a flat strip leans up to 11 degrees. Drawn as such.
- **Frame numbers** assume twelve evenly spaced frames; real rolls are not spaced evenly.
- Four frames in twelve of each twisted strip are poorly seen square on. That is the design, not
  a defect to fix, and it is the cost of the twist.
