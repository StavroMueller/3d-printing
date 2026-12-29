# Striscia: a door top that takes whole strips of 120 film

A side study for the Saliscendi door. The owner asked for a version whose top holds **whole, uncut strips of
developed 120 film** in place of negatives in slide mounts, made with 3D prints, using the film's curve and
playing with light. Three engineers each own one problem and propose a design; a lead reviews and they revise.
This study does not replace the door being built (the Specchio tile, `../specchio.py`).

## The film (looked up 2026-12-29; secondhand figures, not the standard's own text)

- Length of a 120 strip: nominally **820 to 850 mm** (ISO 732:2000, as reported); older rolls reported down to
  about 790 mm. Design for 790 to 850 mm.
- Width: **60.7 to 61.7 mm**.
- 6x6: 12 frames of about 56 x 56 mm. The gaps between frames vary with the camera (2 to 8 mm reported), so
  frame positions along a strip are NOT predictable. About 2.5 mm of clear edge runs along each side of the
  pictures; the leader and tail are clear or black film.
- The owner: "each frame on this film doesn't have to be framed specifically. We could just have no separation
  ... It could just be the strip of film, whatever you think." So no bar or mask is needed between frames:
  the strip can run as one unbroken ribbon. Frame the pictures only if it earns something.
- Base thickness: about 0.1 mm (from memory, not looked up). The film has its own curl along its length and
  cups across its width; both vary with stock, age and humidity.
- These are the owner's original negatives. Hold them by the clear edges and the ends only. No glue, no tape
  on the picture, nothing that rubs the emulsion as it is loaded. They must come out again undamaged, by
  hand, without tools. Daylight fades film over years: say so, do not pretend otherwise.

## The door (fixed)

- Opening measured by the owner: 32 x 83 in. Door 800 x 2096.5 mm, hung on two 3.5 in hinges. A room divider,
  seen from BOTH faces, never slammed, nobody leans on it. Arts and Crafts bungalow, dark shellacked fir trim.
- Frame of stock lumber, crosscuts only (no table saw; a hand saw and a drill): 1x2 stiles on edge (19 wide,
  38 deep), 2x2 top and mid rails (38 x 38), bottom rail of two stacked 2x4s. See `../door.py`.
- Lower part: two 30 x 40 in canvases back to back. **Not negotiable.**
- The top zone is yours: **762 mm wide between the stiles, about 826 mm tall** between mid rail and top rail,
  38 mm deep inside the frame. Parts may stand proud of the frame in the middle of the zone if you say by how
  much; within 60 mm of the stiles and top rail stay inside the 38 mm. Note the arithmetic the owner hinted
  at: a strip (790 to 850 mm) is LONGER than the zone is wide (762) and about as long as it is tall (826).
  The surplus has to go somewhere: into a curve.

## Making (fixed)

- Ender 3 V2, 0.6 mm nozzle. Parts within about 200 x 200 mm, printed WITHOUT supports, each one solid.
  Plain round horizontal holes are fine. Filament: dark wood-fill PLA (brittle) or silk PLA; nothing may
  depend on filament colour or transparency, EXCEPT a lithophane or light-catching part in a pale translucent
  second filament, which the owner has allowed.
- The owner dislikes repetitive per-item hand work and "lots more dowels" (the current door uses five 1/4 in
  hardwood dowels, full width). Few distinct STLs. Do not invent a print-time or weight budget; report
  measured facts.
- Helpers you may import (read-only): `../../corredo/kit.py` (`check_part`, `slab`, `to_mesh`),
  `../../corredo/render.py`, `../saliscendi.py` (`poly`, `prism`), `../rami/comune.py`. Libraries:
  manifold3d, trimesh, numpy, scipy, shapely, matplotlib. Run Python as
  `PYTHONDONTWRITEBYTECODE=1 python3 -I <script>`.

## Rules for the study

- Each engineer writes ONLY inside their own folder under `saliscendi/striscia/`. Change nothing else. Do not
  commit, push or slice.
- Build what you propose: a generator script, the STL(s), and one PNG that shows the whole door top from both
  faces, a close view with film in it, and how a strip is loaded. Run `kit.check_part` on every printed part
  and quote its line. Where you cannot build or check something, say so; never present an unbuilt idea as
  built or a guess as measured.
- Be bold. The owner has twice said the earlier work was not creative enough. A grid of flat rectangles is
  the answer to avoid.
