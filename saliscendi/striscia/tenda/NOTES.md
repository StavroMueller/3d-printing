# Tenda: the strip's end holder, redone (UNTRIED)

**Nothing here is printed, and no film has been punched or hung.** Every figure comes from drawn shapes and
beam sums in `tenda.py` (`python3 -I -B saliscendi/striscia/tenda/tenda.py`).

**This design punches four 1/4 in. holes in each strip, two in the blank leader and two in the blank tail.
The holes do not touch a picture, but they are permanent, and these are original negatives.** The owner
offered it ("i can also hole punch into the ends of the film"); it is still theirs to decide per roll.

## What it is

A strip hangs like a curtain on two pegs at each end. The pegs stand on a bar; the bar is carried by two
printed leaf springs; springs, bar, pegs and foot are one flat print (`tenda-reggi.stl`), the same at both
rails. The foot stands in a pocket in the comb and takes one wood screw. The pocket is printed at the strip's
angle, so the bottom holder of a twisted strip stands turned half round and the half-twist is set by the comb.

A punching clip marks the holes. The owner asked on 2026-12-30 for one small part that clips onto just one
end and is moved to the other (the 861 mm clip-together jig was "a waste of filament"). `tenda-dima.stl` is two
jaws joined along one side, 73 x 12.5 x 16 mm, printed on its side. Slide it over the film from the edge until
the edge meets the throat, with its flush edge at or inside the cut end; dot through the two pen holes. Then
measure 771 mm (30-3/8 in.) along the strip from those dots, move the clip so the notch in its tips sits on
that mark, and dot again. The clip sets the two holes of a pair; the tape sets the distance between pairs, and
the springs take 2 mm of error there. The jaws are 0.25 mm apart at the tips, so the clip stays by light
friction only: hold it while marking. It fixes the distance between the two pairs of holes. That takes the strip's length (790 to 850 mm)
away from the holder: the springs cover only humidity and a hole a little off. Spare film lies beyond the
pegs: down the holder's face, round a 7.5 mm sweep and out along the comb.

Gone: cradle, spool, roller, steel bolt, snip-off ties, comb screws (per door: 14 + 14 + 14 + 14 pieces, 28
ties, 12 screws). Kept: slab, window, frame, seven strips at 84, the twist, Amara's fins, the comb as a plate
on each rail with her fins' stubs and forks.

## The three I weighed

1. **Clamp on a spring bar** (first choice before the owner mentioned punching). The same flat holder, but
   the bar carries a wedge keeper that pinches the leader, and a loose fork cocks the spring while the second
   end is clamped. Two more printed kinds (keeper, fork), four moves, about 3 N of grip by a friction guess,
   and 11 mm of blank needed under the clamp. No holes in the film. This is the fallback if the owner will
   not punch a given roll; it is not built.
2. **Holder standing on end, a 62 mm tall wall as the spring, film wound on a round core.** Takes any length
   by winding, but the spring is a single 0.6 mm wall 62 mm tall and 50 to 60 mm long (0.2 % strain): too
   frail for wood-fill, and winding needs a grip again.
3. **Pegs through punched holes on a spring bar** (built). No grip at all, two moves, one printed kind plus
   the jig. Costs: permanent holes, and a jig printed once.

A leaf spring lying on the comb was also sized and dropped: for 1 N at under 0.3 % strain it must be about
45 mm long and 43 mm wide, wider than the rail is deep.

## Numbers (all computed; the script prints them)

- Spring: two leaves 68 x 8.4, 1.1 thick at the ends tapering to 0.7 in the middle, 0.122 N/mm per holder,
  0.061 N/mm for the pair in series (E 3000).
- Pull: 0.76 N as punched; 0.62 to 0.90 N over +-2.3 mm of humidity; 0.50 to 1.02 N if the hole pairs are
  also 2 mm off. Film stress 0.06 to 0.13 N/mm2.
- Peak strain in a leaf: 0.25 % as punched (7.6 N/mm2), 0.34 % at the worst corner of the band.
- Relaxed by half: 0.38 N (0.31 to 0.45). Relaxed altogether: no pull; the strip hangs from its top pegs
  under its own weight and its tail rests on the bottom pegs.
- Holes: 6.35 mm (assumed punch), two per end 40 apart, centre at least 9.5 mm from the cut end. Bearing on a
  peg 0.8 N/mm2; about 66 N to tear a peg out through the end. Both over 100 times the load.
- Clear between the holes' inner edges: 764.6 mm, for pictures of 694 to 760 mm.
- Film to fin face: 8.6 mm. Holder to fin face: 1.4 mm.

## Unproven, plainly

- **The punch.** The owner confirmed a single round 1/4 in. hand punch (2026-12-29). The template is a marking guide (dot through a
  pen hole, punch on the dot), because I do not know the punch's shape and cannot make a guide that seats it.
  Confirm the punch; if it reaches less than 10 mm in from an edge it will not work.
- **A clean hole.** The tear figures assume a round hole with no nick. Old acetate can be brittle; a blunt
  punch leaves nicks, and a nick is where film tears. Try the punch on a dead roll first.
- **Creep.** PLA under a steady 0.25 % strain will relax; by how much over years I do not know. Half is
  allowed for above. At half, a door thrown a quarter turn in one second could belly the far strip 2 to 10 mm
  against 8.6 mm (the 10 is film as limp as string); at two seconds, under 2.5 mm. Fix if it sags: punch a
  second pair of holes 3 mm further in, or print new holders.
- **Leaves 0.7 mm thick in the middle** on a 0.6 mm nozzle, in brittle wood-fill: one line wide there. They
  sit inside the holder's outline, but a finger can reach them. Silk PLA is the safer filament for this part.
- **Stiffness.** Force scales with the filament's modulus: wood-fill at 2500 gives 0.63 N, not 0.76.
- **Short blank.** A hole needs 12.7 mm of blank at an end. A 790 mm strip with 760 mm of pictures, centred,
  has 15. If the pictures run closer than 12.7 mm to an end, the holes there cut the last picture's margin.
  The owner's "it's ok for the centering to be imperfect" lets the strip be slid on the jig to give the
  short end what it needs.
- **Long strips.** An 850 mm strip punched centred has 39.5 mm beyond each pair of holes; an end takes 38.8
  inside the frame's face, so each tail stands 0.7 mm outside it, inside the trim. Strips up to 848 mm stay inside.
- **Tails over the springs.** A tail lies on the holder's face over the two leaves, which stop 0.6 mm short
  of the face so it should not rub them. A curled tail could still dip into the gap between leaves.
- **Pegs with nothing over them.** A hole stays on its peg by the pull and the peg's 25 degree lean. With no
  pull the bottom holes can come off; the strip then hangs from the top.
- **The twist** itself, as before: untried, and the film is drawn as an ideal shape.
- **One screw** per holder is also all that holds the comb to the rail. Its head sits in a 3.2 mm toe with
  1.1 mm under it.
- **The old stub printed in mid-air.** `parti.stub` (in the comb sliced today) has two small islands per fin,
  the dovetail rail's lower flank and the lip over the groove. `tenda.fin_stub` trims both; Amara's fin still
  fits (0 mm3). `presa/parti.py` itself is not changed.
- **Test boards.** The plate assumes boards 826.5 mm (32-9/16 in.) apart, as the door, not 30 in.: at 30 in.
  the holes would have to be 706.5 apart, inside the pictures.

Daylight fades film over years. Scan the negatives first.
