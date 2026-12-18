# Trifoglio trackball

A printable right-hand trackball body for the Ploopy Nano 2 board with a 38.1 mm ball. The thumb key at 9 o'clock rocks inward on two print-in-place torsion webs and presses the board's switch through an M3 adjuster screw.

## Parts to print

| File | Material | Face on the bed | Supports |
|---|---|---|---|
| `variants/concepts4/trifoglio/trifoglio-bottom.stl` | PETG | desk face | off |
| `variants/concepts4/trifoglio/trifoglio-top.stl` | PETG | flat joint face | off |
| `variants/palm/trifoglio-palm-rest-right-hand-tpu.stl` | TPU, about 15 % infill | flat face | off |

Sliced so far with a 0.6 mm nozzle at 0.2 mm layers.

`variants/concepts3/vite-m3/vite-m3-test-piece.stl` is a 20.5 x 38.4 x 17.4 mm cut of the key and hinge for checking the click before printing a whole top.

## Hardware

- Ploopy Nano 2 board, 38.1 mm ball, three ball-transfer bearings.
- Two M2 screws from the original Ploopy shell, from below, to clamp bottom to top.
- Four M3 x 6 or M3 x 8 screws, from below, at the 3 o'clock end and either side of the key. They cut their own thread in the top.
- One M3 x 6 screw in the key. Drive it in until the switch clicks, then back it off a quarter turn. Set it before the ball goes in.
- Six stick-on rubber feet, 8 mm round and 1.5 mm thick, in the recesses under the bottom.

## The joint between the halves

The bottom carries a tapered lip that seats in a groove in the top with 0.2 mm of air each side, so the halves centre as they close. The first Trifoglio print had a straight lip with 0.45 mm of air and only the two M2 screws, and its seam gaps were uneven. A 0.5 mm shadow groove runs round the seam. The sizes are the `LIP_`, `REVEAL_` and `CLAMP_` constants in `variants/concepts4/common4.py`.

`trifoglio-joint-test-top.stl` and `trifoglio-joint-test-bottom.stl` are the 3 o'clock end of each half, for trying the fit and two of the M3 screws before printing the whole body. Make them with `python3 -I jointpiece.py trifoglio`.

## Status

The owner printed the key test piece and the Vite bottom and confirmed the click and the board fit. The owner also reported that the Trifoglio print works, without saying which of bearing fit, lens fit and sliding were checked. That print was the first joint; the tapered lip, the shadow groove and the four M3 screws have not been printed. The palm rest has not been printed.

Calculated and not measured: click force at the thumb, hinge stress under a hard pinch, the friction the feet need, and the body's weight. The switch figures (Panasonic EVQ-Q2D02W, 0.5 N, 0.2 mm travel) come from distributor summaries of the part named on Ploopy's schematic.

## Ossatura (not printed)

`variants/concepts5/` is a from-scratch body built for low ball friction, with its structure taken from a topology optimisation over the load cases. It keeps the Trifoglio cradle and key. `friction5.py` prints the comparison of ball supports; all its coefficients are textbook ranges, not measurements. `ossatura/ossatura-roller-cartridge.stl` (print three) carries an MR63ZZ bearing on a 3 x 12 mm pin and drops into a bearing seat in place of a ball-transfer unit.

```bash
cd variants/concepts5
python3 -I friction5.py
STEP=0.4 python3 -I build5.py
python3 -I check5.py
```

`derive5.py` reruns the optimisation and needs `pypardiso`.

## Rebuilding the parts

Python 3 with `numpy`, `scipy`, `scikit-image`, `trimesh`, `manifold3d` and `matplotlib`. Each build takes several minutes.

```bash
cd variants/concepts3
STEP=0.4 python3 -I pinza3.py vite-m3
python3 -I testpiece.py vite-m3
```

```bash
cd variants/concepts4
STEP=0.4 python3 -I forma.py trifoglio
```

```bash
cd variants/palm
python3 -I tripalm.py 28
```

Build the Vite base first: `forma.py` cuts the Trifoglio key from it, and `tripalm.py` reads the Trifoglio body. The argument to `tripalm.py` is the height of the palm dome in millimetres.

`check3.py` and `check4.py` scan a build for hanging surfaces, the gap round the key, and the key swept through its travel. `cradle4.py` checks the bearing pockets against the board, screws and key, and with `scan` lists the steepest bearing angle that fits at each position.

## Ripido (not printed)

`variants/concepts4/ripido/ripido-top.stl` is a top with the 7 and 11 o'clock bearings at 36 degrees below the ball's equator instead of 30, to lower the load on the bearings by a calculated 11 %. It fits the Trifoglio bottom. The board under the ball stops these bearings going steeper than about 37 degrees. Build it with `STEP=0.4 python3 -I forma.py ripido`.

## Layout

- `inputs/`: the community Big BTU top and bottom for the Nano 2. The generators read the board pocket, the sensor window and the bearing geometry from these two files. They are third-party work and are not covered by this project's authorship.
- `variants/concepts3/`: the Pinza Vite base body and its button. `pinza3.py` also holds the two earlier button studies, Lamina and Tirante.
- `variants/concepts4/`: the Trifoglio form on the Vite button. `forma.py` also holds the Corona and Sospeso studies; the Sospeso bottom cuts into the board pocket and should not be printed as it stands.
- `variants/palm/`: the TPU palm rest for Trifoglio.
