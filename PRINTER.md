# Printer, materials and hardware on hand

Everything here was stated by the owner or shown by one of the owner's prints between 2026-11-18 and 2026-12-09. Where something is unknown it says so. Update this file when a fact changes.

## Printer

| Fact | Value | Source |
|---|---|---|
| Nozzle | 0.6 mm | owner, 2026-11-21 |
| Layer height used | 0.2 mm | every print in the trackball project |
| Slicer | PrusaSlicer | owner, 2026-11-21 |
| Make and model | not stated | |
| Bed size | not stated. The largest part printed so far is 84 x 90 mm; the palm rest is 125 x 144 mm and has not been printed | |
| Temperatures, speeds, retraction | not stated | |

A 0.6 mm nozzle lays a line about 0.65 mm wide. Size thin features in whole lines and whole 0.2 mm layers.

## Filament

| Material | Notes |
|---|---|
| Inland PETG, opaque | used for tops |
| Inland PETG, transparent purple | used for bottoms |
| TPU | on hand. The earlier wrist rest was designed for it; the Trifoglio palm rest has not been printed |

## Hardware on hand

- Two M2 screws taken from the original Ploopy shell. No spare M2.
- M3 screws, shortest 6 mm, head 3.5 mm tall.
- Calipers.
- Ploopy Nano 2 board, a 38.1 mm (1.5 inch) ball, three ball-transfer bearings in use and three spare.
- Rubber feet: not confirmed. The Trifoglio bottom assumes 8 mm round, 1.5 mm thick.

## What this printer has been seen to do

| Result | Detail |
|---|---|
| Prints flexure hinges in place | strips 0.6 mm thick (3 layers) with 0.8 to 1.0 mm slots beside them and 0.4 mm (2 layers) of air above them came out free, with no supports |
| Prints torsion webs in place | 3.9 mm wide (6 lines), 0.6 mm thick, 4.0 mm free length, 1.0 mm slots, 0.4 mm air under a 45 degree roof |
| Holds a self-tapped M3 | a 2.5 mm printed hole with 4.3 mm of thread took an M3 screw and kept its setting through testing |
| Mating parts | 0.45 mm clearance between top and bottom closes; 0.25 mm has worked as a sliding fit |
| Holes at bed level come out small | a 7.6 x 9.4 mm opening on the first layer would not take a 7.4 x 9.0 mm lens. Give bed-level holes 0.45 mm per side and a 0.4 mm chamfer |
| Bridges | up to about 16 mm between two walls have printed cleanly |

## What has failed on this printer

| Failure | Cause |
|---|---|
| Support material welded a hinge shut, and another hinge snapped when the supports were pulled | supports near a mechanism. Design every part to print with none |
| "Tolerances way off, especially around the button" (2026-12-02) | slots narrower than the proven 0.8 to 1.0 mm. Their size came from an estimate; no working print backed it |
| Hinge strips creased at one spot | strips of even thickness loaded in compression; see `trackball/LESSONS.md` |

## How the owner wants the work done

- Design from physics and 3D printing principles. Do not assume a feature will fail on this printer; if the process should make it, draw it and let a print show otherwise.
- No supports, anywhere.
- Do not trade quality for the owner's print time. A reprint is fine when it makes a better part.
- Show images, not descriptions: renders, sections and before-and-after plans.
- A small test piece that carries the real mechanism comes before a full part.
- State what was checked on the file and what is only calculated.
