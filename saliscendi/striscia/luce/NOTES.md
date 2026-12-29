# Luce: the light (Amara Okafor-Lindqvist), round 2

> **Superseded in part, 2026-12-29 (seven strips in a hollow-core slab; Ines Carrara, by the owner's decision).**
> The text below is the nine-strip study and is kept as the record. `pinna.py` now takes the zone and the fin lines
> from `../porta.py`: six fins, 30 segments (24 `pinna-mezzo`, 6 `pinna-capo`); both STLs are unchanged, byte for
> byte. The three fins right of the middle stand turned half round, so the end combs are mirror images.
> Current light figures: `../curva/NOTES.md` and the output of `pinna.py`. `luce.py` (the fallback) is untouched and
> still drawn for the old 762 mm zone.

Revised after `capo/REVIEW.md`. Two things live here now:

- `pinna.py`: the **guard fin and the light for the merged design** (Ines's twisted strips between my fins,
  located by Tobias's comb). Writes `pinna-mezzo.stl`, `pinna-capo.stl`, `pinna.png`, `pinna-facts.json`.
- `luce.py`: **Persiana, the fallback**, revised per the review's item 6. Writes `luce-*.stl`, `luce.png`,
  `luce-facts.json`.

Run either with `python3 -I -B <file>`. Every figure below marked *computed* is printed by the script; anything
about brightness is an *estimate*; nothing here has been printed, loaded or lit.

## 1. The guard fin (`pinna.py`)

Eight fins at x = 87, 171, ... 675, midway between Ines's strips. No groove; a fin touches no film.

- 5.2 thick, 69 deep (15.5 proud of each face) up to y = 726.5, easing to 38 deep by y = 766.5, so the last
  60 mm under the top rail are inside the frame. Long edges bevelled 1.6 at 45 degrees, leaving a 2 mm nose.
- Stance and joint are Tobias's (`presa/INTERFACCIA.md` sections 3 and 4), built here from his numbers: foot at
  y = 4.0, head at y = 821.0, **five segments**, joints 156.25 apart, a 36 mm half-lap with a dovetail rail and
  groove. Four identical segments 192.25 long and one tapered top segment 192.0 long: **two STLs, 40 pieces,
  2151 cm3 solid**. 192.25 mm is inside the 210 bed and inside the brief's "about 200".
- `check_part`: both segments lie flat, 0 mm2 overhang, bed OK.
- Computed: the four lower segments are identical and identical turned over (0.0000 mm3); joined segments share
  0.000 mm3; film against fins 0.000 mm3; fins against stiles and rails 0.000 mm3; his `lap_rail` and mine have
  the same volume.
- Guard, computed on Ines's film as drawn: the film reaches 31.7 mm from mid-depth and the fin 34.5, so the fin's
  edge stands **2.8 mm** beyond the film, not 3. Film comes no nearer a fin's face than 7.7 mm.

For Ines's assembly: `FIN_X`, `fin_positions()`, `fin_half_depth(y)`, `fin_segment(k, joint=lap_joint)` (print
axes; `joint=None` gives flat ends; any function `joint(k, end, long) -> (add, cut)` can be passed), `place_fin(i, k)`,
`fins_in_place()`.

Open between us:

- **Ines's spools run into the fins** as `curva.py` stands today: 692.7 mm3, up to 1.4 mm deep, at y 19 to 33 and
  784 to 798 (a cradle with its spool is 78.5 long in a 78.8 bay, and it is turned). Cradles alone: 0.
- Tobias's note gives the groove floor as 7.6; his `parti.lap_cut` makes 7.8. With 7.6 the rail binds by 0.09 mm
  a side (12.6 mm3 shared). I followed the code.
- The fin's head still has its 1.6 mm bevel inside his fork. If the fork needs a square corner, say so.

## 2. The light between the fins (computed)

Share of the zone between the spool cores, both faces and both senses of the angle. Film is Ines's ideal twist.

| off square | bare daylight | film seen through | film against a fin wall | fin alone | stile |
|---|---|---|---|---|---|
| no fins, 0 | 47.9 | 52.1 | 0.0 | 0.0 | 0.0 |
| **plain fins** 0 | 42.7 | 52.1 | 0.0 | 5.2 | 0.0 |
| 15 | 21.8 | 52.3 | 0.6 | 24.1 | 1.3 |
| 30 | 8.7 | 42.3 | 7.7 | 38.5 | 2.8 |
| 45 | 2.1 | 17.1 | 24.9 | 51.7 | 4.1 |
| 60 | 0.1 | 0.7 | 27.8 | 65.4 | 6.0 |

The no-fins figure agrees with the lead's and Ines's 47.9 %. What the table says, plainly:

- The fins do what a louvre does. Daylight falls from 43 % square on to 9 % at 30 degrees and 2 % at 45.
- They do it by hiding film as well. At 45 degrees half of what you see is fin wall and only 42 % is film.
  At 60 degrees it is two thirds fin. **This door is a picture square on and a fence from the side.**
- Bare lines do not stop at about 25 degrees, as the review estimated. The last ones pass at 65 degrees, at
  y 764 to 788, where the fin is only 38 deep and the film is nearly flat.
- Film against a fin wall, the light-box effect, is never more than 28 % of the zone.

## 3. Reducing square-on daylight: the trade (candidates, not exported)

| | bare daylight square on | distinct fin shapes | STLs | solid |
|---|---|---|---|---|
| plain fins | 42.7 % | 1 | 2 | 2151 cm3 |
| bellied fins, waists in an arch, up to 20 thick | 34.8 % | 5 | 25 | 4241 cm3 |
| same, up to 40 thick | 30.3 % | 5 | 25 | 5515 cm3 |
| same, uncapped (55.4 thick) | 29.3 % | 5 | 25 | 5787 cm3 |
| bellied fins, waists level, uncapped | 29.1 % | 2 | 10 | 5872 cm3 |
| **leaves** slotted into plain fins, arch | 30.7 % | 1 fin + 1 leaf | 3 | 2151 + 221 cm3 |
| leaves, waists level | 30.3 % | 1 fin + 1 leaf | 3 | same |

- *Bellied fin* (the review's candidate): the fin thickens where the film beside it narrows, 7 mm clear of the
  film. It prints standing on end (0 overhang) but the fat segments are up to 322 cm3 each, and no joint is
  designed for it. The arch costs five fin shapes, not four; a level row of waists costs two.
- *Leaf* (mine): a 3 mm pale blade on the fin's centre line, across the gap, slotted into the plain fin. One leaf
  shape serves every strip because the fin has slots every 25 mm and the leaf hangs at the slot nearest each
  waist. 28 half-leaves (196 x 26 x 3, flat), 221 cm3. It gets within 1.4 points of the belly for 6 % of its
  plastic, and the arch costs nothing. Not designed further: 7 of 27 slot heights fall in a lap joint.
- Neither gets below about 29 %. The limit is the 7 mm kept between plastic and an untried twist.
- Off square the two candidates change little (30 degrees: 7.8 and 8.5 % against 8.7 %).
- In dark filament both become black diamonds on the daylight. See `pinna.png`.

The decision between arch and level, and between belly, leaf and nothing, is the lead's.

## 4. Pale fins and dark fins (`pinna.png`; brightness estimated)

The fin holds nothing, guards and louvres the same in any filament: the tables above do not change.

- **Dark fins lose** the lit wall behind the film off square (up to 28 % of the zone goes from glowing amber to
  near black), and from the bright room the fins read as black bars instead of pale ones.
- **Square on, dark loses almost nothing**: a fin is a 5.2 mm line either way.
- With bellies or leaves, dark turns the filled gaps into black shapes. Pale ones take the colour only if the
  filament really does; that is unmeasured.

## 5. Persiana, the fallback (`luce.py`)

Twelve strips in grooved fins, each waving through the depth. Changed this round:

- **(a) Combs, not dowels.** The three lower dowels and 36 tubes are gone. Tobias's combs at 63.07 mm
  (`parti.layout_63`, fork holds at both rails) set the pitch. Header blocks are 0.4 mm short of their bay, so
  the 25-face stack is gone. Computed: 0.0 mm3 of anything crosses the middle 49.9 mm of a strip below the header
  blocks. The fork's cheeks stand at each strip's edges, within 2.55 mm of the fins, below y = 12.
  One dowel remains, behind the header blocks, to carry them.
- Edge hold, narrowest film hard to one side: 0.67 mm nominal; **0.97 with fins 0.3 thick, 0.37 with fins 0.3
  thin**; widest film's play 0.20 and 0.80. With the 0.3 mm of play in the fork as well: 0.07 mm.
- **(b) U-turn R 12.5**, not 9.5. The wave now swings 15 (film 4 mm inside each face).

  | strip | in the turn, hidden | down the far side, two layers deep |
  |---|---|---|
  | 790 | 4.1 | 0 |
  | 820 | 34.1 | 0 |
  | 850 | 39.3 | 24.8 |

  **When a strip's upper blank is shorter than these, picture goes into the turn and is not seen.**
- **(c) The push is untested.** The lead's estimate for round 1: the grooves multiply the push by about 2.1, the
  head needs 0.25 N to enter R 9.5 times 2.6 round it, and the film buckles at about 0.57 N. The same sums for
  this revision: 2.03, 0.14 N, 2.57, so 0.92 N at the mouth against 0.57 N. By her method it still fails for a
  strip long enough to go right round. A developing reel is ratcheted, not pushed.
- `check_part`: five fin STLs and the header block, bed OK; overhang 306 to 399 mm2 a fin (1.3 mm groove
  bridges); longest piece 207.25 mm, inside the bed and over "about 200". 64 pieces, 6 STLs, 2574 cm3.
- Clashes 0.0000 mm3 in all 24 film cases; fins and blocks against the combs 0.000; 0 of 96,162 lines pass bare.

Withdrawn: **"nothing stands behind a picture."** In round 1 three tube bars stood behind every strip. Now the
U-turn and one dowel stand behind the header blocks, and no bar crosses a strip below them.

New weak points, stated plainly:

- With the dowels gone a fin is four segments keyed by 1.5 mm tongues and held only at its ends. Its three joints
  must be glued: 39 glue joints. It cannot take Tobias's lap, because both faces are groove.
- Nothing holds a fin between the combs, 817 mm apart, and the film's hold is under 1 mm.
- R 15 is what the depth allows, not what the design allows: see the handback.

## 6. Computed and estimated

Computed: every share, clash, length, volume and `check_part` line. Estimated: every brightness and colour in
both pictures, the 15 % sideways glow of a pale fin, the push. Assumed: Ines's film as an ideal twist.
