# Presa, interface for the merged design (Tobias Renko)

> **Superseded in part, 2026-12-29:** counts, comb cuts, the stub side of right-hand fins and the grip's section
> have changed for seven strips in the slab's window. See the note at the top of `NOTES.md`; `parti.py` is the
> authority. The joint, the pegs, the fork and the hanging-strip mechanics below are unchanged.

Everything here is built by `presa/parti.py` and can be imported from it (`import parti`); the names in
`code` are the module's constants. Zone coordinates as in the brief and in `curva.py`: x across from the
left stile's inner face, y up from the top of the mid rail, z through the door, 0 at mid depth, + to the front.

## 1. The comb on the rails

- `parti.comb(pitch, sockets, cradle_seats, ...)` builds one segment; `parti.rail_combs(layout)` the row for a rail.
- A flat plate `COMB_T = 4.0` thick, 38 deep (z -19 to +19), screwed to the top of the mid rail and to the
  under side of the top rail. **Everything that used to sit on a rail now sits on the comb**: the bottom
  datum is y = 4.0, the top datum is y = 826.5 - 4.0 = 822.5. Ines: with AXIS 30.5 the span between seated
  spool axes becomes 757.5, not 765.5.
- 84 mm layout: fins at x = 87 + 84 i (i = 0..7), strips at x = 45 + 84 i (i = 0..8). Five segments per rail,
  cut at x = 178, 346, 416, 584 (7 mm beyond a fin, mirrored about the middle). 63.07 mm layout: fins at
  x = 2.6 + 63.07 i (i = 0..12), cut at mid bay: x = 97.2, 286.4, 475.6, 664.8.
- Screws: two per segment, 4.2 mm holes with a countersink, ten per rail. A cradle's own screw also passes
  through the comb (4.2 mm hole at the strip's centre).

## 2. Cradle seat (Ines)

- At each strip centre: a 4.2 mm through hole (the pivot screw goes through cradle and comb into the rail) and
  four stop pegs, 4.0 mm across, 3.0 tall, that bear on the two long edges of a base plate **14.0 wide**. Peg
  centres are 27.0 along the cradle and 9.15 off its centre line. The pegs are placed at the seat's design
  angle, so the angle is printed. The second screw and its arc slot are not needed.
- Angle sign as `curva.spin`: positive brings the right-hand edge towards the viewer.
- What I need from the cradle: base plate 14.0 wide and flat for at least 30 mm each side of its centre;
  nothing but the base below 3.2 mm at the peg positions; a base no longer than 76.6 (round 1's). At 84 mm
  pitch a 76.6 cradle clears a fin's face by 0.7 to 1.1 mm: do not let it grow.

## 3. Where a fin stands (Amara)

- Fin thickness `FIN_T = 5.2`, centred on its line: x_f - 2.6 to x_f + 2.6.
- A fin is `FIN_LEN = 817.0` long: foot on the bottom comb at y = 4.0, head at y = 821.0, 1.5 below the top comb.
- **Five segments, not four.** A joint that carries bending needs a lap, and four segments with laps are
  over 230 mm long. Joints are 156.25 apart (`JOINT_PITCH`): segments 0 to 3 are 192.25 long and identical,
  segment 4 is 192.0 long and carries the taper. So two fin STLs.
- Bottom hold: a printed stub on the comb, 2.55 thick, 36 tall, 38 deep, on the +x half of the fin's thickness.
  This is so for all eight fins (`MIRRORED_STUBS = False`), which is how `luce/pinna.py` places them; checked, 0 mm3.
  It costs five comb STLs on the mid rail. If the four right-hand fins were turned over instead (`MIRRORED_STUBS = True`),
  the right-hand segments would be slicer mirrors of the left and the mid rail would need three. Ines or the lead may choose.
  The fin's foot is the same half-lap as every other joint (below) and slides on from the front.
- Top hold: a fork under the top comb. Two pairs of cheeks at |z| = 16 to 19, 12 tall, slot 5.5. The fin's
  head must be **a plain square end, full 5.2 thick, at least 38 deep (z -19 to +19) over its top 14 mm**.
  It is free to rise and fall there, so the fin's length does not have to match the frame.

## 4. The joint a fin segment carries (Amara: take this outline)

In the segment's print frame: s along its length, d across its depth (0 at mid depth), t up from the bed.

- `LAP = 36.0`. Over the last 36.0 mm at **both** ends of segments 0 to 3, and at the low end only of segment 4,
  the fin is cut to half thickness: keep t = 0 to `LAP_T = 2.55`, remove above. Full depth, square across.
- On the lap face (t = 2.55), measured from the segment's own end:
  - a dovetail **rail** centred 9.0 from the end: 5.0 wide at its root, 7.4 wide at its top, 1.2 high
    (so it reaches t = 3.75), running the full depth;
  - a dovetail **groove** centred 27.0 from the end: 5.2 wide at the face, 7.8 wide at its floor, 1.3 deep (45 degree flanks; an earlier copy of this note said 7.6, which was wrong, and Amara caught it),
    running the full depth.
- `parti.lap_cut(depth)` is the solid to subtract and `parti.lap_rail(depth)` the solid to add, for a lap whose
  end is at s = 0 and which runs to s = 36; mirror in s for the other end. `parti.fin_segment(depth, top=False)`
  builds a plain rectangular segment with the joints on, as a reference.
- Alternate segments are turned over about their long axis (0, 2, 4 one way; 1, 3 the other), so the outline
  of segments 0 to 3 **must be the same seen from either face**: symmetric about mid depth. Each joint goes
  together by sliding one piece across the other's depth; it then cannot pull apart, slide lengthways or open.
- The lap's depth at a joint may be anything from 38 up. The stub is 38 deep and centred.

## 5. The leader grip on the spool (Ines)

- `parti.grip_section()` is the cross-section to extrude for the film-carrying length of the spool, in place of
  the round core with a slit; `parti.grip_body(length)` is that length with its two end flanges;
  `parti.roller()` is the loose pin. Axis at the origin, print standing as the spool does.
- The film bears on an anvil of radius `ANVIL_R = 7.0` about the axis: the same 7.0 mm core. Nothing the film
  touches is tighter. `FILM_E` is unchanged.
- Over 95 degrees of the core stands a hood, 1.8 thick, whose outer face is 9.5 from the axis at its lip and
  12.4 at its open back. **Envelope: a 12.4 mm radius about the axis over the film-carrying length.** The
  channel under it is 0.7 wide at the lip and 3.6 at the back and holds a 2.6 mm printed roller.
- The hood is carried by a flange at each end of the core, `FLANGE_T = 1.6` thick, outside the film's width:
  the grip is `CORE_LEN + 2 x 1.6` long between the journals. The cradle's gap must grow by 3.2 - 3.5 (the
  lower flange replaces the 3.5 cone) = it may shrink by 0.3; I suggest leaving 66.6.
- With the hex journals the spool can be seated every 60 degrees, which is 7.6 mm of film per step. The lower
  spool's float has to cover half of that (3.8 mm) on top of the 5 mm the lead asked for.
- A spool takes up to 0.73 turn of spare film on the bare core before the film would meet the hood's back.

## 6. What I import from you

Nothing at build time. `parti.py` reads `curva.py` and `luce.py` only inside its clash check, and says so if
either will not import.
