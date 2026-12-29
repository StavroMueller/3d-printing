# Presa (Tobias Renko), second round

> **Superseded in part, 2026-12-29 (seven strips in a hollow-core slab; Ines Carrara, by the owner's decision).**
> The text below is the nine-strip study in the built 762 mm door and is kept as the record. What changed in
> `parti.py` since: the zone comes from `../porta.py` (594 x 826.5, seven strips, six fins); a rail's comb is three
> 198 mm segments in two STLs, the end ones mirror images (`MIRRORED_STUBS = True`), cut under the third and fifth
> cradles; comb angles are read from `curva.comb_angles()` and the STLs are exported with them; the grip's hood has
> one outer arc of 12.4, a ramp fills the back down to the core (the tail slot is gone, the leader stops there), the
> channel is open at the top (no roof, no roller port) and the lower flange is a 23 mm disc. The roller is unchanged.
> Current figures: `../curva/NOTES.md` and the output of `parti.py`.

**Presa as a door top is stopped.** The lead's reasons stand and I add one. It is a grid: eleven framed rows, 22 %
of the height in rail. It is 127 pieces and 132 lift-and-drop operations on originals. And the even ripple was
computed for film with no curl, while the ripple's own radius (28 to 39 mm) is the same size as a real roll's curl,
so alternate waves would not match. The round 1 files (`presa.py`, `disegno.py`, `presa.png`, four `presa-*.stl`)
are left as they were; the round 1 notes are at the end of this file.

What I supply to the merged design is in `parti.py` (run `python3 -I -B parti.py`), drawn in `parti.png`, with the
datums in `INTERFACCIA.md` and the owner's test in `PROVA.md`. Nothing is printed or tried.

## 1. The comb (`comb`, `rail_combs`, `layout_84`, `layout_63`)

- A 4.0 mm plate the depth of the rail, screwed on, five segments a rail (178, 168, 70, 168, 178 at 84 mm;
  97.2, 189.2 x 3, 97.2 at 63.07 mm). Ten screws a rail, plus the nine cradle screws that pass through it.
- Cradle seat: a through hole for the cradle's pivot screw and four pegs at the design angle, bearing on the
  14 mm base. The angle is printed; the second screw and its slot go (18 screws fewer).
- Everything now stands 4.0 off each rail: the spool axes are 757.5 apart, not 765.5.
- STLs at 84 mm with round 1's angles: 5 for the mid rail, 3 for the top rail. Three for the mid rail if the
  right-hand fins are turned over (`MIRRORED_STUBS`). At 63.07 mm, forks only: 2, the same top and bottom.
- Checked: 0 mm3 against Ines's 18 cradles and against Amara's 40 fin segments (`luce/pinna.py`).

## 2. The fin's joint and stance (`fin_segment`, `lap_cut`, `lap_rail`, `stub`, `fork`, `fin_stance`)

- **Five segments, not four.** A joint that carries bending needs a lap; four lapped segments are over 230 mm.
  Segments are 192.25 (four alike) and 192.0 (the tapered head). Amara has built to this.
- Joint: 36 mm half-lap, a dovetail rail and a dovetail groove on each lap face, so every end is the same and
  alternate segments are turned over. It goes together by sliding across the depth and then cannot pull apart,
  slide lengthways or open (checked by moving it: 76 and 82 mm3 in the way; 0 the way it slides).
- Foot: the same lap on a stub printed on the comb, inside the fin's own 5.2 mm, because a 76.6 mm cradle leaves
  0.7 to 1.1 mm beside a fin and no cheek fits there. Head: a fork of four short cheeks at the frame's faces,
  where a turned cradle does not reach; the head floats 1.5 mm so the fin's length need not match the frame.
- Stance under 1 N at mid-height, against 7.7 mm of film-to-fin clearance: 3.1 mm with the four inner joints
  glued (3.7 in wood-fill at E 2500, 3.9 if the stub is 0.1 loose); 4.5 dry and tight; **8.8 dry with every
  dovetail 0.1 mm loose, which fails.** So: glue the four inner joints on the table (32 joints), leave the foot dry.
- **No spine, no dowels, nothing to cut or drill** beyond the comb screws.

## 3. The leader grip (`grip_section`, `grip_body`, `roller`, `grip_numbers`)

- The film stays on the 7.0 mm core the whole way: that is the smallest radius, leader included.
- Over 95 degrees of the core stands a hood; the channel under it narrows from 3.6 to 0.7 mm towards the lip and
  holds a loose 2.6 mm printed roller. Pulling the film rolls the roller into the narrowing: it locks if friction
  is above 0.095. Pushing film in frees it. The clamp is a line across the full width, on leader, 8 mm in.
- The back of the hood has a 1.2 mm slot: a skew, punched or taped end sticks out and is not clamped.
- Walls 1.8 mm. Envelope 12.4 mm from the axis. Up to 0.73 turn (33 mm) of spare film winds on the bare core.
- Pull-out: about 3.5 N, set by the hood (a crude beam estimate), against 0.1 to 1 N of spool weight.

## 4. The hanging strip (`hanging`, `door_motion`, `overshoot`)

Assumed: film E 4000 N/mm2, 0.13 thick, 61.7 wide, 1.3 g/cm3; door swung a quarter turn in 1 s.

- A 0.13 N spool is too light. The far strip bellies 5 to 26 mm towards a fin (clearance 7.7), the range being
  film stiff in its own plane to film as a string. At 0.5 N it is 2 to 8 mm, at 1.0 N 1 to 4 mm. First swing 2.8 to
  12 Hz; a swing overshoots the steady figure by 1.2 to 1.65 through the door.
- Air is not counted and in open air would be three times the inertia. The fins shelter it; I cannot say how much.
- Curl: with the lower spool held sideways in its slot, a 30 mm curl moves a twisted strip 0.6 mm at 0.13 N. It
  shows instead as a 1.5 N mm couple on each spool. If the spool merely hung, the waist would stand off 11.6 mm.
  **The slot matters more than the weight for curl; the weight matters for the door's swing.**
- A twist with no wrinkles would need about 88 N of pull. No weight gets near. The test decides.

## Unproven

- Everything printed: the dovetail fit above all, since 0.1 mm of looseness doubles the fin's movement.
- The grip: that the roller starts to bite without a nudge; friction of film on the print; the hood's strength;
  that a loose roller is not lost when an empty spool is tipped (it drops in through a 3.1 mm port in one flange).
- The stub is 2.55 mm thick across its layer lines (2.1 N/mm2 per newton of touch: a shoulder would break it).
- Ines's spool with its foot disc is 78.5 long in a 78.8 bay and meets the fins (692 mm3 as placed today).
- Hex journals seat every 60 degrees, 7.6 mm of film a step: the float must cover 3.8 mm more than the lead's 5.
- The cradle angles in the comb are round 1's. If Ines changes them, the comb is rebuilt from her numbers.

## Round 1 notes (the stopped design, for the record)

Eleven horizontal strips on edge, each buckled into 13 waves between a V at each stile and pinned by its clear
edges in 7.6 mm notches in 3 mm blades. 127 pieces, four STLs, two upright dowels. Ripple 9.4 to 14.2 mm, smallest
radius 28.5 mm, nothing proud of the frame, posts across 2.16 % of the picture. Loading: leader into the left V,
lift-swing-drop at twelve nodes, tail sprung into the right V. See `presa.png`.
