# Striscia: whole strips of 120 film in the door's top

A side study, asked for by the owner on 2026-12-29. It does not replace the door being built (the Specchio
tile, `../specchio.py`). **Nothing here is printed and no film has been tried.**

Three engineers (subagents) each designed a door top for whole, uncut strips of 120 film; a lead reviewed them;
they revised once into one merged design. The brief is `BRIEF.md`; the review is `capo/REVIEW.md`.

| Folder | Whose | What |
|---|---|---|
| `curva/` | Ines Carrara | **The merged design** (`curva.py`, `curva.png`, `NOTES.md`): seven strips hung between spools, five with a half-twist, in bays between guard fins, in a frame set in a window in the slab. Also her cradle and spool |
| `presa/` | Tobias Renko | Round 1: rippled horizontal strips (`presa.py`), stopped by the lead. Round 2: combs, fin joint, leader grip, mechanics (`parti.py`), and the owner's test sheet `PROVA.md` |
| `luce/` | Amara Okafor-Lindqvist | The guard fin and light tables (`pinna.py`); round 1 design, strips in grooved fins, kept as the fallback (`luce.py`) |
| `capo/` | Margit Oyelaran-Voss, lead | `REVIEW.md` and her probes (the nine-strip study; not reworked) |
| `porta.py` | shared | The door as bought, the window, the frame, the zone, strip count and pitch; all three read it |

## Where it stands

Reworked on 2026-12-29 for seven strips in the bought door: a flush hollow-core slab, 813 x 2032 x 35 mm, with a
window 636 x 906 cut through it and a 1x2 and 2x2 frame (632 x 902.5, zone 594 x 826.5) held by lattice trim.

- The top: 78 printed pieces from 9 STLs, 26 small screws into the rails, 14 steel bolts (3/8 in.-16 x 2-1/2 in.,
  the spools' weights), 24 glue joints. Wood: one 8 ft 1x2, one 8 ft 2x2, three 8 ft lengths of 1/4 x 1-3/8 in.
  lattice, crosscuts only (cut list in `curva/NOTES.md`). Holds 7 rolls (84 frames).
- Square on, 54 % of the zone is film and 41 % bare daylight; four of a twisted strip's twelve frames are seen
  under half width. Hung flat on the same parts: 72 % film, 23 % daylight.
- The window is 100 mm below the slab's top edge, so that a knob (centre up to 979 mm above the bottom edge) sits
  below the trim. Measure the strike hole before cutting; the height is `WINDOW_TOP` in `porta.py`.
- The spool was redrawn before any printing: no overhang, a 23 mm foot, and strips from 772 to 884 mm wind on
  with nothing under 7.0 mm radius. The roller is unchanged. The cradle works as before but prints
  with a tie under each hook's lip, which would otherwise start in mid-air: snip the two out before use.

## The owner's word, 2026-12-29

"I like it! the film will not crease or keep the twist". Taken as the owner's decision to go ahead with the
twist on their own judgement of their film; `presa/PROVA.md` has not been reported as run. Proof G-code in silk
PLA was delivered the same day: one cradle and spool (`curva/curva-proof.stl`), one grip roller
(`presa/presa-rullo.stl`), one fin segment (`luce/pinna-mezzo.stl`). Final G-code waits on the proof.

`prova.py` writes `striscia-proof.stl`, the plate to hang one strip: two cradles, two spools, three rollers
(one spare), 76.6 x 117.7 x 69.7 mm on the bed. Needs two 3/8 in.-16 x 2-1/2 in. hex bolts. **The spool changed
after the plate was last sliced: slice it again** (`print.toml` here); the earlier G-code and its 4 h 4 min,
50 g figures are for the old spool, as is the earlier `curva/curva-proof.stl`.

## Open, by the engineers' own account

- The twist: a half-twist is not a shape film takes without strain; it will wrinkle or facet a little. Untried.
- The frame is 1.5 mm proud of each face, so the trim stands 1.5 mm off the door's skin: pack that gap or the
  frame can move in the window.
- Door swing: with a 0.56 N spool a quarter turn in 1 s bellies a strip 1.6 to 6.8 mm against 6.7 mm of
  clearance to a fin (5.4 mm for the longest strips); it clears for certain only at a slower swing (2 s: up to
  1.7 mm).
- Each rail's comb is three 198 mm segments; the two joints fall under a cradle each.
- Run scripts with `python3 -I -B` (`-I` ignores `PYTHONDONTWRITEBYTECODE`).
- Daylight fades film over years. Scan the negatives first.
