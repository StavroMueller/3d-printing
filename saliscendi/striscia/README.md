# Striscia: whole strips of 120 film in the door's top

A side study, asked for by the owner on 2026-12-29. It does not replace the door being built (the Specchio
tile, `../specchio.py`). **Nothing here is printed and no film has been tried.**

Three engineers (subagents) each designed a door top for whole, uncut strips of 120 film; a lead reviewed them;
they revised once into one merged design. The brief is `BRIEF.md`; the review is `capo/REVIEW.md`.

| Folder | Whose | What |
|---|---|---|
| `curva/` | Ines Carrara | **The merged design** (`curva.py`, `curva.png`): nine strips hung between spools, each with a half-twist, in bays between guard fins. Also her cradle and spool |
| `presa/` | Tobias Renko | Round 1: rippled horizontal strips (`presa.py`), stopped by the lead. Round 2: combs, fin joint, leader grip, mechanics (`parti.py`), and the owner's test sheet `PROVA.md` |
| `luce/` | Amara Okafor-Lindqvist | The guard fin and light tables (`pinna.py`); round 1 design, strips in grooved fins, kept as the fallback (`luce.py`) |
| `capo/` | Margit Oyelaran-Voss, lead | `REVIEW.md` and her probes |

## Where it stands

- The merged top: 104 printed pieces from 13 STLs, 38 screws, 18 steel bolts (3/8 in.-16 x 2-1/2 in., the
  spools' weights), 32 glue joints, no added lumber or dowels. Holds 9 rolls (108 frames).
- Square on, 52 % of the top is film and 43 % bare daylight; four of a twisted strip's twelve frames are seen
  under half width. Hung flat on the same parts: 72 % film, 23 % daylight.
- **The first test is the owner's, with no printing: `presa/PROVA.md`** (half-twist a roll that does not matter).
  If the film creases or keeps a set, the strips hang flat or the fallback is used.

## The owner's word, 2026-12-29

"I like it! the film will not crease or keep the twist". Taken as the owner's decision to go ahead with the
twist on their own judgement of their film; `presa/PROVA.md` has not been reported as run. Proof G-code in silk
PLA was delivered the same day: one cradle and spool (`curva/curva-proof.stl`), one grip roller
(`presa/presa-rullo.stl`), one fin segment (`luce/pinna-mezzo.stl`). Final G-code waits on the proof.

`prova.py` writes `striscia-proof.stl`, the plate to hang one strip: two cradles, two spools, three rollers
(one spare). Sliced in silk PLA with `print.toml` here: 4 h 4 min, 50 g, 5 mm brim. Needs two 3/8 in.-16 x
2-1/2 in. hex bolts. The slicer warns of a floating part: the 24 mm2 roof in the grip's hood.

## Open, by the engineers' own account

- The twist: a half-twist is not a shape film takes without strain; it will wrinkle or facet a little. Untried.
- Door swing: with a 0.51 N spool a quarter turn in 1 s bellies a strip 1.9 to 8.2 mm against 6.7 mm of
  clearance to a fin; it clears for certain only at a slower swing (2 s: up to 2.1 mm).
- Strips over about 823 mm lay leader over the grip's hood.
- Tobias's comb STLs on disk still carry round 1 angles; `curva.py` builds them with the right ones.
- Run scripts with `python3 -I -B` (`-I` ignores `PYTHONDONTWRITEBYTECODE`).
- Daylight fades film over years. Scan the negatives first.
