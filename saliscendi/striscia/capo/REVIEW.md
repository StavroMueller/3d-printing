# Striscia, first round: lead's review

Margit Oyelaran-Voss. I read the three NOTES, looked at the three PNGs, read the scripts, re-ran each engineer's own
checks without exporting, and wrote three probes of my own (`prova_curva.py`, `prova_presa.py`, `prova_luce.py`;
their output is in the `.out` files beside them). Nothing here has been printed or tried with film, by anyone.

## Decision in five lines

1. **Presa stops as a door top.** It is the grid the brief told us to avoid. Tobias is reassigned.
2. **Tortile has the only figure**, and it is the only design that reads the same from both faces. It is not yet
   safe for originals: unguarded film outside the frame, a twist nobody has tried, and slack that lets a strip swing.
3. **Persiana is the most careful engineering and the least striking door.** Square on it is twelve stripes with
   three bars across them, and black from the bright room. It cannot have a square-on figure by construction.
4. **A merged design is better than any single one:** Tortile's twisted strips, standing in bays between Persiana's
   fins made deep enough to guard them, located by a printed comb that comes from Presa. Described below.
5. **The merge is gated by one test that needs no printing:** half-twist a strip that does not matter. If the film
   refuses, the twist is dead and revised Persiana is what the owner gets.

## Verdict table

| | The idea | Strongest point | Fatal or serious flaws | Verified / not |
|---|---|---|---|---|
| **Tortile** (Ines) | Nine vertical strips between spools; the inner seven make a half-twist, waists rising to an arch | A figure that reads across the room, identical on both faces. Film is held by its ends only and never pushed through anything. Two STLs | Serious, not fatal. Film stands 12.7 mm outside the frame on both faces with nothing beside it. The half-twist is not a shape film can take without straining. Fixed cores plus slack. 48 % of the top is bare daylight square on. A third of each twisted strip is seen under half width | Verified: every number in her table that is geometry. Not verified: that film survives the twist; the grip; anything printed |
| **Presa** (Tobias) | Eleven horizontal strips on edge, buckled into 13 waves between V blocks, clear edges in notched blades | The only design where the film's surplus length actually becomes the curve, and the mathematics is right. Its tightest bend (28.5 mm) is far gentler than the others' tightest (5.0 and 9.5 mm) | **Fatal on look and on making.** 11 rows of framed rectangles; 22 % of the height is dark rail. 127 pieces. 132 lift-swing-drop operations on originals to fill it. A 3 mm lattice 742 mm wide held only at its ends. The even waves assume film with no curl | Verified: elastica (independently), clearances, piece count. Not verified: that real film alternates evenly; any press fit |
| **Persiana** (Amara) | Twelve vertical strips with their clear edges in wavy grooves between thirteen fins that act as louvres and light boxes | No bare daylight and nothing outside the frame, both proved. The fin as a wall that is behind the film for one viewer and beside it for the other is the best light idea in the study | Serious. Stripes square on, and dark from the bright room (her own words). 100 pieces. 800 mm of original pushed up a printed groove, which my estimate puts at the film's buckling load. Up to 64 mm of a strip's end goes round a 9.5 mm turn and out of sight. 25 printed faces in series against 0.67 mm of edge hold. Leans on pale filament for 52 pieces | Verified: track length, radii, clashes, the bare-light test, the one-STL flip. Not verified: every brightness; the push; the tail manoeuvre |

## Tortile (Ines Carrara), in detail

What the owner would see, from the PNG: a row of amber hourglasses with tall lens-shaped openings between them, the
waists climbing to a shallow arch. It is the one sheet of the three where I can tell what the door is from the
thumbnail. It is also half window: my probe puts film at 52.1 % of the width and bare daylight at 47.9 %, averaged
over the height between the cores. Dense negatives beside raw daylight will read as dark shapes; the gaps win.

Claims I checked and found right:
- Both `check_part` lines (cradle 76.6 x 36.0 x 43.2, spool 14 x 14 x 78.7, 0 mm2 overhang each).
- All clash figures 0.000; the spool slides out after a 4.5 mm lift and is blocked without it (18.7 mm3).
- Printed parts reach +-18.45 of +-19. Film 12.7 mm proud on strips 2 to 8; nearest stile 104 mm, nearest top rail 84 mm.
- Wind-on: 0.03 / 0.36 / 0.70 turn for 790 / 820 / 850 mm.
- Helicoid edge 0.84 % longer than the centre line (my closed form without the 7.25 mm offset: 0.80 %).
- "About four frames of twelve under half width": 33 % of the length of each inner strip, 4.0 frames. 16 % is under a quarter width.

Claims I found wrong or misleading:
- **The picture and the 0.000 clash figures are of a shape the film will not take.** A helicoid with no pull on it
  puts the centre line in 0.27 % compression. Against the strain at which a sheet 0.13 mm thick and 61.7 mm wide
  buckles, that is about 180 times too much. The film will wrinkle or facet. She says "soft facets" in her notes;
  the sheet shows none. If it facets, the ridges cross the pictures, and the scale for their radius is about 8 mm
  (order of magnitude only, from memory of the twisted-ribbon literature, not looked up). That is the size of a
  spool core, across the image, for years.
- **"About 3 mm of slack" is not a small number.** A strip 3 mm longer than the distance between its cores can
  belly 29 mm sideways at mid-height; 1 mm gives 17 mm. And the cores are fixed: a 0.3 % humidity change in length
  (the figure Tobias assumed) is 2.3 mm on 765, so a strip hung snug in winter is either slack or pulled in summer.
  Pulling original negatives is not acceptable.
- Zone height is 826.0 in `curva.py`; `door.facts` and the other two say 826.5.
- "Smallest film radius 5.0 mm" is tighter than the film's own spool core (5.9), by her own figures. It is on
  leader, but it is a number to remove, not to explain.

Not verified by anyone: the friction grip (a 790 mm strip has 2.6 mm to spare beyond two 11 mm slits); a 7 mm
hexagon neck (42 mm2, layer lines across it) under a 79 mm column in brittle filament; the 1.5 mm slit lip; that
one screw and a slot hold an angle.

## Presa (Tobias Renko), in detail

What the owner would see, from the PNG: eleven rows of brown rectangles divided by dark rails and thin posts. The
"at a distance" thumbnail is a mesh. The ripple, which is the whole idea, is +-9 to +-14 mm deep on a 57 mm
half-wave and does not show square on except as shading. Tobias saw it himself ("a ripple, not a grand curve").

Claims I checked and found right:
- The elastica. I solved it again by shooting, without his elliptic integrals: 790 mm gives 28.4 degrees, +-9.35 mm,
  radius 38.8 mm, 0.096 N; 850 mm gives 41.4 degrees, +-14.24 mm, 28.5 mm, 0.086 N. Identical to his.
- 127 pieces, four STLs, the `check_part` lines (21 mm2 overhang on the end blocks), zone and stack arithmetic.
- Film through printed parts: 0.0000 mm3 away from the ends. The 1.19 mm3 he reports is the square film end in a sharp V, as he says.
- Nothing proud of the frame. Posts 2.16 % of the picture band.

Claims I found wrong or weak:
- **"The waves even out by themselves" assumes film with no curl.** The ripple's own radius is 28 to 39 mm. A strip
  that keeps a lengthwise curl of 60 mm radius has half that curvature built in before it is touched. Alternate
  waves bow with the curl and against it, so they will not be equal, and may not alternate.
- "Rails cover none of the picture" holds for a 56.0 mm picture centred on the strip. The spare is 0.55 mm on the
  widest film. A camera gate a little over 56, or a picture 0.6 mm off centre, is behind a rail.
- The lattice is a sheet of 3 mm blades 742 x 824 mm held at its two ends. One rail, if it were a single ribbed
  piece, moves 3.6 mm under a 0.5 N touch at mid-span; at each joint the rib stops and the section drops from
  397 to 34 mm4, with a press key at 0.15 clearance for a hinge. He flags it. I rate it worse than he does.
- The narrowest film is held by 1.3 mm at its top edge and frees its foot with a 1.2 mm rise.
- Two 850 mm dowels into blind holes in rails 826.5 mm apart can only go in before the frame is closed. Not said.

Why it stops: criterion 2 (it is stripes, crossed by posts, in a frame of rails) and criterion 3 (127 pieces, and
132 node operations, each one tipping the edge of an original into a 7.6 mm notch). No revision of the same idea
fixes both. Nine waves instead of thirteen is still a ladder.

What survives: his mechanics, which were the only ones in the study I could reproduce to three figures; the comb
(a notched printed rail that sets a pitch); "the film is the spring"; and his habit of counting his own repetition.

## Persiana (Amara Okafor-Lindqvist), in detail

What the owner would see, from the PNG: from the dim room, twelve mottled amber stripes with three black bars
across them and a dark band under the top rail. From the bright room, a nearly black panel with twelve pale lines.
The clever part, the chequer of full pictures and slits, appears only at 35 degrees and beyond, in the small
panels at the upper right of her sheet. Her thumbnail is honest and it is stripes. She says so.

Claims I checked and found right:
- Track from rail to turn 786.0 mm (my quadrature: 785.99). Wave radius 359.2 mm, steepest tilt 10.4 degrees.
- 790 / 820 / 850 mm strips run 4.0 / 34.0 / 64.0 mm past the start of the turn.
- All 24 film clash cases 0.0000 mm3; printed parts against dowels and frame 0.000.
- The bare-light test: 97,074 lines, none through. It is a sound test and the only one of its kind in the study.
- One middle STL serves both kinds of fin (0.004 mm3 differ). 100 pieces, 2678 cm3 solid. All seven `check_part` lines.
- The 0.87 mm web where grooves cross is confined to two patches a segment, the larger 4.8 mm2. Better than "about eight places a fin" suggested.

Claims I found wrong or misleading:
- **"Nothing stands behind a picture" is contradicted by her own dowels.** Three spacer tubes 11 mm across pass
  12 mm behind or before every strip: 33 mm of each, 4.2 %. They are the three black bars on her sheet.
- **The wave is not where the film's length goes.** It uses 5.99 mm of surplus in 722 mm. The length goes round a
  9.5 mm turn and down a blind groove behind a header block, two layers deep. Twelve 6x6 frames run 694 to 760 mm,
  so an 850 mm strip has 90 to 156 mm of blank film shared between its ends in a proportion nobody controls.
  Whenever the upper blank is shorter than the overrun, picture is bent to 9.5 mm and hidden. The notes mention
  the radius and not this.
- "Fits 762 exactly, no slack" (she flags it): thirteen fins and twelve spacers are 25 printed faces in series, and
  the narrowest film pushed to one side keeps 0.67 mm in the other groove. Hard over, the picture is 0.18 mm from a fin.

Not verified, and my estimate is against it: the push. The strip weighs 0.087 N; the groove's turning multiplies
the push by about 2.1; driving the head into the 9.5 mm turn adds about 0.25 N, times about 2.6 for friction round
the half-turn. The film panel between its two grooves buckles at about 0.57 N. Those are the same size. This is my
arithmetic with assumed stiffness and friction, not a test, but it says the developing-reel precedent does not
settle it: a reel is loaded by ratcheting, not by pushing from the far end.

Also: pale filament. The brief allows a pale translucent second filament for a light-catching part. Here it is 52
of 100 pieces and the whole effect. That is the owner's call, not ours, and he has said before that designs must
not depend on a particular filament.

## The merged design: Tortile in a persiana

Each design is missing what another has. Tortile has the figure and no protection. Persiana has the protection and
no figure. Presa has a way of locating many identical parts without measuring. So:

1. **The film and its ends are Tortile's.** Nine strips at 84 mm pitch, held by their leaders on spools in cradles
   under the top rail and on the mid rail. The inner seven make a half-twist with the waists rising to an arch;
   the outer two lean. Nothing touches a strip between its two ends and nothing is pushed anywhere.
2. **Between the strips stand Persiana's fins, without grooves.** Eight fins on the lines midway between strips, at
   87, 171, 255, 339, 423, 507, 591 and 675 mm from the left stile, each 5.2 mm thick. With no groove, the 0.87 mm
   web, the foot and head variants, the U-turn, the header blocks and the spacer tubes all go. The fins are 69 mm
   deep wherever film stands outside the frame (the film reaches 31.7 mm from the mid plane; 3 mm to spare), so
   15.5 mm proud of each face, and taper back to 38 mm by 60 mm below the top rail, as the brief requires. The
   nearest fin is 87 mm from a stile. Ideal film comes no nearer than 7.7 mm to a fin.
3. **The fins do three jobs.** They guard the film: a sleeve or a shoulder meets fin edges 84 mm apart, not a
   negative. They close the bare light off square: at a waist the open gap is about 32 mm beside a 69 mm fin, so
   no straight line passes more than about 25 degrees off square (40 with a 38 mm fin). And they are Amara's light
   box: the wall that the slanted film throws its colour on, which is the question Ines asked the other two.
4. **Top and bottom, a printed comb (Tobias's pettine) screwed to each rail** carries the fin feet and the cradle
   pivots at a pitch that is printed, not measured. It replaces Persiana's 25-face stack and Tortile's eighteen
   cradles set by eye.
5. **The lower spool floats.** It rides free in a vertical slot, unable to turn, and its own weight (about 0.13 N)
   keeps the strip straight. No fixed slack, no pull when the film shrinks. This is Tobias's "the film is the
   spring" turned into "the spool is the weight".
6. **No horizontal dowel crosses a bay** between 50 mm above the mid rail and 80 mm below the top rail: film stands
   outside the frame from 55 mm above the mid rail (strips 2 and 8) to 84 mm below the top rail (strip 5), and
   sweeps the whole depth in between.

What is not solved, and I am not pretending it is: square on, the lens gaps still pass daylight (about 48 % less
the fins' 5.5 %); a fin of four printed segments held only at its ends is limp across the door; the twist itself.
The first two are assigned below. The third is the test.

If the test fails, the twist is dropped and revised Persiana goes to the owner as the safe design, described
honestly as stripes that come alive off square.

## Changes required, one revision round

Note for all three: `python3 -I` ignores `PYTHONDONTWRITEBYTECODE`. My first probe runs left a `__pycache__` in each
of your folders, which I removed. Use `python3 -I -B`, or set `sys.dont_write_bytecode` as my probes now do.

### Ines Carrara: owns the merged assembly, in `curva/`

1. Take the zone from `door.facts` (826.5), not a typed 826.0. Check: your span prints 765.5 or you say why not.
2. Put the eight fins (Amara's) and the two combs (Tobias's) into your assembly, clash checks and PNG. Check: film
   against fins 0.000, and the nearest approach printed, for every strip.
3. Replace fixed cores and "about 3 mm of slack" with a floating lower spool: free to rise and fall at least 5 mm
   (0.3 % of 765 is 2.3 mm each way, plus the 2 mm the twist takes up), not free to turn, not able to leave its slot
   when the door swings. Check: the spool clears its cradle over the whole travel; print the film's sideways belly
   at the top and bottom of the travel. It must be under the film-to-fin clearance.
4. Remove the 5.0 mm radius. No film, leader included, under 7.0 mm. Use the grip Tobias delivers. Check: the
   smallest radius line in your output reads 7.0 or more.
5. Stop drawing the twist as proved. Until the test is run, the sheet's title and the notes' first paragraph say
   the twist is untried, and the sheet shows a second drawing of the same door with every strip hung flat or leaning
   only, which is what the owner has if the twist fails on one roll or on all. Check: both drawings are on the PNG,
   both faces each.
6. Cut the fitting work. Eighteen cradles each turned by eye and locked with a second screw is the repetitive hand
   work the owner dislikes. The design angle of each cradle is to be a printed stop in the comb (Tobias, item 2);
   keep the pivot only if it earns something. Check: state screws and per-strip hand operations, before and after.
7. Answer for the bare light with Amara (her item 2): the PNG's square-on view must be drawn with the fins in it,
   and the film and bare-daylight percentages printed by the script, square on and at 15, 30 and 45 degrees.
8. Say on the sheet which frames of twelve are seen under half width square on (four, by my count) and that they are
   read from the side. The owner chooses rolls for the twisted bays knowing that.
9. Spool in brittle filament: the 42 mm2 hexagon neck and the 1.5 mm lip go, or you show why they hold. Check:
   the smallest section that carries load across layer lines, in mm2, printed by the script, with the load it
   sees when a spool is lifted out by its foot disc.

### Tobias Renko: Presa stops; you supply three parts and the mechanics, in `presa/`

1. Close Presa: one paragraph at the top of your NOTES saying it is stopped and why (my reasons, or better ones).
   Leave the files.
2. The comb. Your pettine, rebuilt as a rail segment screwed to the under side of the top rail and the top of the
   mid rail, with a socket for a fin foot every 84 mm and a seat for a cradle pivot between them, with a printed
   stop at each cradle's design angle. Pitch is a parameter: it must also build at Persiana's 63.07 mm with fin
   sockets only. Check: `check_part` lines; segments fit the bed; clash 0 against Ines's cradles and Amara's fins;
   screws per rail stated; distinct STLs stated (mirror in the slicer does not count as a second STL, a different
   angle does).
3. The fin's joints and stance. A fin is four printed segments, 5.2 x 69 mm, standing 826.5 mm between the combs,
   with nothing crossing a bay between 50 mm above the mid rail and 80 mm below the top rail. Design the joint
   between segments and the hold at each comb. Check: computed sideways movement of the fin at mid-height under
   1 N, with the joint's own stiffness counted and not assumed rigid; it must be less than the film-to-fin
   clearance Ines prints. If it needs a spine, say what it is, how many, and what the owner must cut or drill.
   Persiana uses four dowels and the present door five; the owner has said he does not want more.
4. The leader grip, for Ines's spool. No radius under 7.0 mm. It must hold a 790 mm strip, which has almost nothing
   to wind on, by something better than friction in a slit; touch leader only, across the full width; take an end
   that is cut skew (your own observation), punched by a drying clip, or carrying a stub of the tape that held it
   to its backing paper (my recollection of how 120 comes back from a lab; check one of the owner's rolls or ask).
   No wall under 1.2 mm. Check: `check_part`; the film path's smallest radius printed; a computed pull-out force.
5. The mechanics, which you do well. For a strip between a fixed upper core and a floating lower spool: tension from
   the spool's weight; sideways belly and period of swing when the door is opened briskly; whether a strip can
   reach a fin or the next strip. State the stiffness and thickness you assume. Then put your own curl objection to
   work: what a lengthwise curl of 30, 60 and 120 mm radius does to a hanging twisted strip.
6. Write the test sheet for the owner (see the last section): one page, pass and fail stated as things he can see.

### Amara Okafor-Lindqvist: owns the fin and the light; keeps Persiana ready as the fallback, in `luce/`

1. The guard fin. Your fin without grooves: 5.2 thick, 69 deep, tapering to 38 by 60 mm below the top rail, in
   segments that lie flat on the bed. Joints and feet are Tobias's (his item 3); the outline, the edges and the
   surfaces are yours. Check: `check_part` lines; distinct STLs stated (I expect two: full depth, and the tapered
   top); solid volume measured; bed fit with the real number (your 209.2 mm middle segment is inside a 220 mm bed
   and over the brief's "about 200": say which it is, do not round it).
2. The light, for the twisted geometry. Redo your seen-table for Ines's film between your fins: at 0, 15, 30, 45 and
   60 degrees off square, the share of the zone that is film seen through, film seen against a fin wall, fin wall
   alone, and bare daylight. Check: the square-on bare-daylight figure agrees with Ines's script and with mine
   (47.9 % before fins).
3. Then reduce the square-on daylight, and show the price. One candidate, yours to accept or beat: let the fin
   thicken where the film beside it narrows, so the fin fills part of each lens-shaped gap as a pale body that
   takes the colour. Report the daylight figure before and after, and the count of distinct STLs it costs: the
   waists are at different heights in different bays, so this may cost four fin shapes, and then I will weigh it
   against a level row of waists. Do not decide that trade for me; show it.
4. Draw both faces in both filaments: pale fins and dark fins. State in one line each what the door loses in dark.
   It must still hold, guard and louvre in any filament. Fifty pale pieces is the owner's decision.
5. Withdraw "nothing stands behind a picture" wherever a dowel, tube or header stands behind one, in the notes and
   on the sheet.
6. Persiana as fallback, kept short. (a) Replace the three lower dowels and 36 spacer tubes with Tobias's comb at
   63.07 mm pitch top and bottom, so nothing crosses a picture and the 25-face stack is gone; check: zero bars
   across film square on, and the edge hold on the narrowest film stated for fins 0.3 mm thick or thin.
   (b) The U-turn: raise the radius to the most the 38 mm depth allows with the film 4 mm inside each face, and
   state for 790, 820 and 850 mm strips how many mm of strip are hidden and how many are two layers deep; say
   plainly that picture goes into the turn when the upper blank is short. (c) Leave the push as untested and put my
   estimate beside yours. Do not spend the round on a square-on figure for Persiana: it has none, and that is why
   it is the fallback.

## The first physical test

**Half-twist a strip of developed 120 film that does not matter. No printing.**

Take one uncut developed roll the owner would not miss (a blank, fogged or failed roll is ideal; it must be real
120 film, because curl and cup are the point). Clip each end by its leader between two bits of card in a bulldog
clip. Hang the top clip from a screw in a board or a door frame. Turn the lower clip half a turn and let it hang by
its own weight with a second clip added, so the leaders are about 765 mm apart. Stop the lower clip from turning
back without holding it up: let its handle rest against a second screw. Then:

1. Look along it against a window. A smooth twist shows the window's reflection sliding along the strip unbroken.
   **Fail:** the reflection breaks at a line across the picture area (a ridge or facet), or any bend looks tighter
   than the film's own spool.
2. Push the middle sideways 10 mm and let go; open and close a door beside it. **Fail:** it kinks, or it does not
   come back to the same shape.
3. Leave it a week. Take it down beside an untwisted strip cut from the same roll, or a photograph of how it lay
   before. **Fail:** it has kept a twist or a ridge.

Pass on all three: the merged design goes ahead and the next test is one printed spool, cradle and fin segment.
Fail on any: no twist. Revised Persiana is the design, and its first test is the one Amara named, a foot and a
middle fin segment printed twice and a scrap strip pushed up the grooves.

This test costs the owner one dead roll, ten minutes and a week's wait, and it decides which door we are designing.
Steps 1 and 2 give a first answer on the day.
