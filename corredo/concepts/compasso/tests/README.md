# Compasso test coupons

Eleven small prints cut out of the real Compasso parts (round three: handle on its land, skids; then coupon 10 for the handle's redrawn detent) by `../coupons.py`, so a coupon that fits proves that fit in the case. See Results at the foot for what has been printed. Print them in the order of the table: the spine seam and the rack decide whether the concept is worth a full tray, and the handle's first print decides whether the handle's land is.

## Parts to print

| # | Coupon | Files (`compasso-test-<n>-<name>-…`) | Material | Face on the bed | Supports | Hardware | Time |
|---|---|---|---|---|---|---|---|
| 1 | seam-spine | `plate-PETG` (or `head-side-PETG` + `nut-side-PETG`) | PETG | floor | off | 1 x M3x8, 1 nut | about 37 min |
| 4 | rack | `plate-PETG` (or `spine-notch`, `foot-bar`, `rear-rail`), `clip-TPU` | PETG, TPU | cut face; outside face; floor; clip on its foot | off | none | about 72 min |
| 8 | handle | plate 1: 2 x `shell`, 2 x `link`, 2 x each `spring-soft/standard/firm`, 4 x `cup`; plate 2: `land-front` + `land-rear` | PETG | as in `modules/maniglia`; land pieces on their floor | off | 4 x M3x30, 2 x M3x12, 8 x M3x8, 14 nuts, 2 lock washers | about 369 min (two plates) |
| 10 | detent | `plate-PETG` (or `end-a`, `end-b`, `link`, `spring-soft/standard/firm`) | PETG | ends on their cut face; link and springs flat | off | 2 x M3x20, 2 nuts | about 33 min |
| 2 | seam-cross | `plate-PETG` (or `head-side-PETG` + `nut-side-PETG`) | PETG | floor | off | 1 x M3x6, 1 nut | about 27 min |
| 6 | tooth | `plate-PETG` (or `panel-PETG` + `tooth-PETG`), `shoe-TPU` | PETG, TPU | panel outside face; tooth and shoe on their side | off | 1 x M3x20, 1 nut | about 31 min |
| 3 | hinge | `plate-PETG` (or `tray-leaf-PETG` + `lid-leaf-PETG`) | PETG | cut face; outside face | off | 85 mm of 1.75 mm filament | about 32 min |
| 9 | skid | `wall-PETG`, `lid-edge-PETG`, `skid-TPU` | PETG, TPU | floor; outside face; skid on its outer face | off | none | about 27 min |
| 7 | runner | `rail-PETG`, `strip-TPU`, `strip-tight-TPU`, `pad-TPU` | PETG, TPU | rail: the face the channels open on; TPU: foot | off | none | about 10 min |
| 5 | nest | `tray-stub-PETG`, `ball-trackball-TPU`, `fiio-pocket-TPU` | PETG, TPU | floor | off | none | about 149 min |
| 11 | knocks | `corner-PETG`, `catch-wall-PETG`, `catch-lid-PETG`, `catch-PETG`, `bumper-TPU` | PETG, TPU | corner on its floor; catch wall on its cut face; lid piece outside face down; catch on its side; bumper foot down | off | 1 x M3x8, 1 nut, 1 lock washer | about 31 min |

Times are volume divided by flow (PETG 6 mm3/s, TPU 1.8 mm3/s) for a 0.6 mm nozzle at 0.3 mm layers. They are not sliced; expect more with travel and heat-up. Hardware in total, coupon 8 apart: one each of M3x6, M3x8 and M3x20, three nuts, a filament offcut. Coupon 8 uses the handle's own hardware, which then goes into the case.

`coupons.png` shows each coupon assembled. `coupons.json` holds the same table as data.

## What each one proves

**1 seam-spine.** A 30 mm slice of the spine at the screw at x = 66: both flanges, the V tongue, the counterbore and the nut slot at full height. Drop the nut down its slot, push the halves together, drive the M3x8 from the head side. Pass: the nut falls to the bottom without a tool and does not turn, the tongue seats with no visible gap, the screw pulls up firm with its head below the wall face, and the halves cannot be slid past each other by hand. Nut tight or loose: `M3["slot_w"]`, `M3["slot_t"]`. Tongue tight: the `0.15` grow in the `tongue(...)` calls in `build_tray`. Head proud: `M3["cbore_h"]`.

**4 rack.** Three pieces and a clip: the spine with the 40 degree notch, 40 mm of the lid's foot bar on its strut edge, and the rear-rail corner. Lay the bar in the notch and lean on it at about 55 degrees from the desk; push the clip up through the rail from below and snap the bar into it. Pass: the bar drops in and lifts out freely but cannot roll out forwards or backwards under a hard push; the clip's wings stop it at the underside, the bar snaps in with a click and takes a deliberate pull to release. Notch tight: the `3.2` radius in `RACK_CUT`. Latch too weak or too stiff: the `2.5` half-mouth and `BARREL + 0.05` bore in `clip()`, then `CLIP_W`.

**2 seam-cross.** The same joint on a cross seam, where the walls are thinner and the M3x6 ends flush with the far face of the nut. Pass: as coupon 1, and the screw can be tightened firmly without stripping out of the nut. If the engagement feels short, the cure is in `XS_H` / `XS_N` (thicker walls) and an M3x8 in the two cross-seam `joint(...)` calls, at the cost of about 1 mm of pocket length.

**6 tooth.** One hold-down tooth, its TPU shoe and a 45 x 50 mm piece of laptop panel with the window, ledge, cheeks and pivot. Slide the shoe onto the tooth's dovetail from the side, set the tooth between the cheeks, drop the nut into its slot from the underside, fit the M3x20. Pass: stowed, the tooth lies flush and its tip rests on the ledge; a fingernail in the notch flicks it up; at 90 degrees its back lands flat on the window wall and it will not go further; the screw sets how stiffly it turns. Tooth binds in the window: `TOOTH_W` (the window is fixed at 14.0). Shoe loose: the `0.1` clearance in `rib(...)` in `build_tooth`. Lip height over the laptop's edge: `BASE_T`, which is still an assumption.

**3 hinge.** Knuckles 2, 3 and 4 of the front hinge: two on the tray rail, one on the lid, with 15 mm of real panel. Push a filament offcut through. Pass: the pin goes in by hand, the lid leaf swings from closed to past 180 degrees without rubbing and with under about 0.5 mm of side play. Pin tight: `PIN`. Knuckles rub: the `0.2` end gap in `segs`, or the `4.6` trough radius in `build_tray`. Look at the root of the lid knuckle too: over the tall cable stack the relief is stepped, so the root now stands on 2.1 mm of panel instead of 1 mm; flex the leaf and see that it does not whiten there.

**8 handle.** The handle's first print as `modules/maniglia` defines it (both shells, both links, all three spring strengths, the cups; no grip yet), and as a second plate the land cut from the two right tray quadrants: the cross seam, four keys, eight bores and eight nut traps, four entered from below and four from above. Assemble the cassette, drop the nuts into the land, offer the cassette up on its keys and run in the eight M3x8. Pass: every nut drops and holds without a tool; the keys seat; the seam under the cassette closes with the bolts tight; the links swing out to their stop and click home on each spring strength. Choose the spring before printing the grip. The detent was redrawn after this coupon's first print (see Results): the shells, links and springs of that print are superseded, the cups and the land are not. Try coupon 10 before reprinting the shells. The links were then thickened against a sideways knock on the bar (a 10 mm foot, a 1.2 mm rib and a wider waist on one face; the pin end is unchanged): shells and links of any earlier print are superseded again; the cups, the redrawn hook springs and the land are not. Each link goes in flat face toward the shell half whose pocket is shallow at that end; it will not seat the other way up. A nut that will not drop: `NUT_T`/`NUT_AF` in `maniglia.py`. A key that binds: `KEY_W`.

**9 skid.** The front skid, its stretch of wall with the recess and two dovetail rails, and the lid edge above it. Slide the skid down the rails, lay the lid edge on top. Pass: the skid slides on by hand and stays on when pulled outward and when dragged along a table edge; it stands 1.8 mm proud; with the lid piece on, it cannot rise. Too tight: `SKID["crest"]` down by 0.2. Falls off: `SKID["crest"]` up, or `SKID["rail_h"]`.

**7 runner.** The attachment that replaces the mushroom stems on every runner, laptop pad and handle sole: a TPU strip whose back is a dovetail keel (2.4 mm at the neck, 3.4 at the crest, the flank slope of the skid's rails), pressed into an undercut channel. The rail is as wide as the spine flange (6 mm, so the PETG either side of the channel is the real 1.2 mm) and as thick as the laptop panel (4.2 mm, the thinnest roof); it carries a 40 mm runner channel and a 14 mm pad channel. Print the rail with the channels' mouths on the bed and the TPU foot down. Start one end of the keel in the channel and work along it a few mm at a time with the back of a spoon; no glue. Pass: the strip goes home by hand along its whole length, sits 0.3 mm proud, cannot be picked out with a fingernail, does not come out when the rail is dragged along and across a table edge under a firm hand, and comes out with a small blade under one end and pliers. Do the same with the pad. `strip-tight` is the same strip with a 3.6 mm crest, as wide as the channel: try it if `strip` comes out too easily, and say which of the two you would keep (the case then needs only its TPU reprinted, not its PETG). Will not go in: `KEEL["under"]` down by 0.1 in `modules/maniglia/maniglia.py` (one dictionary for runners, pads and soles). Comes out: `strip-tight`, or `KEEL["play"]` to 0. Height: `FOOT`.

**5 nest.** The ball socket and one corner of the trackball pocket in TPU, in the stub of tray they sit in (two closing walls added so the nest is held on all four sides), and the FiiO pocket alone. The FiiO's size is a manufacturer figure, so it is the clean test of the squeeze. Pass: the nest drops into the stub with slight play and does not buckle; the ball seats in the floor hole and stays when the stub is turned on edge; the FiiO pushes in with a firm thumb, stays in when the piece is held upside down and shaken, and comes out at the scoop without bending the player. Too tight or loose: `GRIP` in `compasso.py` (it reads `kit.TPU_GRIP`; override it there rather than editing `kit.py`), then `TW`. Nest tight in the tray: `GAP`.

## Rebuilding

```bash
cd corredo
python3 -I concepts/compasso/coupons.py
```

**10 detent.** The handle's redrawn click on its own: the left end of one shell and the right end of the other, cut down to what holds the link and spring pockets (end-a 6.4 mm, end-b 10.4 mm: it takes the link's thick foot), one real link, and one hook spring of each strength (soft, standard, firm: told apart by how far the bending beam is cut down; firm is full height). Press a spring into end-a: spine against the end wall, lug under the roof, nose toward the pivot; it should snap past the small lip on the end wall and stay in when the piece is turned over. Drop the link on its sleeve flat face down (boss and rib up), lay end-b on top turned over, and pin the pair with an M3x20 through the pivot and another through the clamp hole. Swing the link by its tip. Pass: a distinct click at each end of the swing with every spring, the link held without rattle at both ends, the heel hard against its stop at out, and no spring falling out of an upturned shell. No click or a rattle: the nose is not reaching the heel, raise `RIDE` or `SEAT` in `maniglia.py`. Link will not pass, or a spring whitens at its root: lower them, or thin `T_ROOT`. Spring will not snap in or falls out: `LIP_OUT`. The link and the chosen spring are the real parts and go into the cassette; this coupon is not on the one-plate print.

**11 knocks.** The two new fits of the durability pass; nothing else in that pass has a fit to prove. (a) The tray's front low corner, cut at 36 mm, with its corner post inside and a keel channel standing up the corner on the diagonal, and one TPU corner bumper (the keel strip of coupon 7, 30 mm long, with a taller foot cut off square at the case's end). Press the bumper in from one end. Pass: it goes home by hand, stands proud of the round corner but not of the two flat faces beside it (lay a rule along the end face), cannot be picked out with a fingernail, and stays in when the corner is knocked on a table edge. The channel's top end closes under a short bridge: look for sag there. Will not go in or falls out: `KEEL` as for coupon 7. (b) The lid catch: a piece of the tray's up edge with the boss, a piece of the back panel's edge with the notch, the lip and the gap, and the catch itself. Drop the nut down the boss's slot, put the catch on with the M3x8 and a lock washer, and nip the screw until the catch turns stiffly. Lay the lid piece on the wall piece. Pass: with the catch upright the lid piece cannot be lifted; a thumb on the tail turns it about 27 degrees and the lid piece lifts past the finger; the catch stays where it is put when the pieces are shaken; the finger does not rub the lip (0.5 mm over it) and its top is not proud of the panel. Finger too tight in the notch: `CATCH["lip"]` down by 0.2. Catch too loose on its screw: a second lock washer. If this is printed in a brittle filament, load the finger by lifting the lid piece hard once and look for a crack at its root.

It imports the built parts from `compasso.py` and slices them with boxes; change a parameter there and the coupons follow.

## Everything in one go

`compasso-test-all-PETG.stl` and `compasso-test-all-TPU.stl` hold every coupon piece, in the quantity needed, packed
5 mm apart inside the 210 x 210 mm usable bed: one plate per filament. PETG is 31 pieces and about 10.4 h; TPU is
6 pieces and about 2.2 h (by volume, not sliced). One failed piece can spoil the whole plate, so the per-coupon files
above remain the safer first print.

`plate-map.png` is the top view of both plates with every piece tagged `<coupon><letter>`. In the slicer, do not
re-arrange the plate or split it into objects, or the map no longer matches.

### Off the plate, onto the bench

1. Before lifting anything, lay out nine cups or squares of paper numbered 1 to 9.
2. With the map beside the printer, lift the pieces one coupon at a time and drop each in its cup. The small grey
   ones are all coupon 8: four cups (8f) and three pairs of hook springs, soft (8c), standard (8d) and firm (8e); find
   each on the map. They can also be told apart by shape: the firm spring's beam is full height, the standard's is cut
   down a little and the soft one's by half. Bag each pair and mark it as it comes off.
3. Do the same for the TPU plate: 4d to cup 4, 5a and 5c to cup 5, 6c to cup 6, 7b to cup 7, 9c to cup 9.
4. Clear strings from nut slots, hinge bores and keel channels with a pick. Do not sand or file a mating face: a fit that
   needs filing is a result to report, not to hide.
5. Hardware for all nine: 1 x M3x6, 9 x M3x8, 2 x M3x12, 1 x M3x20, 4 x M3x30, 17 nuts, 2 lock washers, 85 mm of
   1.75 mm filament, the M3 hex key.

Then test in this order, each against its paragraph in "What each one proves": 1, 2 (two minutes each, and they tell
whether the printer's holes run tight before anything else is judged), 3, 4, 6, 9, 7, 11, 5, and 8 last because it is
the long one. Note each as pass, tight or loose, with which feature. Every miss names its parameter above.

## Results

The first one-plate PETG print ran out of filament above about 21 mm, so pieces taller than the handle shells
(1a, 1b, 2a, 2b, 4c, 8g, 8h, 9a) are cut short and their coupons can only be tested in part until reprinted.

| # | Coupon | Result | Notes |
|---|---|---|---|
| 3 | hinge | pass (owner, 2026-12-10) | no changes |
| 1 | seam-spine | pass in part (owner, 2026-12-10) | cut-short pieces: nut slot, counterbore and screw clamp tested; tongue seat at 29 mm not yet |
| 2 | seam-cross | pass in part (owner, 2026-12-10) | cut-short pieces: nut slot and M3x6 clamp tested; tongue seat not yet |
| 4 | rack | skipped (owner, 2026-12-10) | not tested |
| 5 | nest | skipped (owner, 2026-12-10) | not tested |
| 6 | tooth | pass (owner, 2026-12-10) | hex key access to the M3x20 pivot head is cramped by a small lip in front of it; owner: "not a big deal". To do: open the approach (the lid seam screws use the same 12 mm access) |
| 7 | runner | FAIL (owner, 2026-12-11) | the mushroom-stem plugs that hold the TPU to the PETG are too small and delicate to work as printed. The same stems hold the pads and the handle's soles |
| 9 | skid | pass on the dovetail (owner, 2026-12-11) | "dovetail works fine": the TPU skid on its rails. The wall piece was cut short, so the lid shutting it in is not yet tested |
| 8 | handle | FAIL on the detent (owner, 2026-12-10) | cassette assembles and the links swing, but the spring leaves do not engage the link heels: no click at all. Designed engagement is 0.5 mm, inside this printer's tolerance. Cassette on the land: "works fine" (owner; land pieces were cut short, so the four low bolts and the keys only) |
