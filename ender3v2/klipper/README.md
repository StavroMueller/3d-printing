# Klipper on the Ender 3 V2 (board 4.2.2)

Status: written, **not yet run on the printer**. Every value marked `CHECK` in `printer.cfg` is a
starting point. The old firmware (mriscoc) and its presets stay in the repo until the move is proven.

| File | What |
|---|---|
| `printer.cfg` | The machine: pins, limits, extruder feed, CR Touch, bed mesh. Copy to the Pi's config folder. |
| `macros.cfg` | `START_PRINT` and `END_PRINT`. Same routine as the old start G-code: heat, home, load the saved mesh, purge. |

`mainsail.cfg` is not here: Mainsail OS installs it.

## Moving over, in order

1. **Before flashing**, write down the Z offset from the printer's screen. It does not transfer, but it tells you roughly where the new one will land.
2. Flash Mainsail OS to the Pi's card, join it to the network, open Mainsail in a browser.
3. Build the printer firmware on the Pi: `cd ~/klipper && make menuconfig`, choose **STM32F103**, **28KiB bootloader**, **serial on USART1 PA10/PA9**, then `make`.
4. Copy `~/klipper/out/klipper.bin` to the printer's microSD under a name it has not seen before (for example `klipper-1222.bin`), put the card in, power the printer on. The stock screen stays blank or frozen from here on: that is expected.
5. Connect the Pi to the printer by USB. On the Pi run `ls /dev/serial/by-id/` and put that path in `[mcu] serial:`.
6. Upload `printer.cfg` and `macros.cfg` in Mainsail (Machine tab), then **Firmware restart**.

## First checks, before any print

Do these in the Mainsail console, in this order. Keep a hand near the power switch for the first moves.

1. `QUERY_PROBE`, `BLTOUCH_DEBUG COMMAND=pin_down`, `pin_up`: the probe answers.
2. `G28`: X and Y home to the front left, then the probe homes Z over the middle of the glass.
3. **Probe offsets.** Put a dab of marker under the nozzle, lower it to touch paper, note X/Y. Jog until the probe pin sits on the mark, note X/Y. The difference is `x_offset`, `y_offset`.
4. `PROBE_CALIBRATE`, then `SAVE_CONFIG`: sets `z_offset`.
5. `PID_CALIBRATE HEATER=extruder TARGET=230`, `SAVE_CONFIG`; `PID_CALIBRATE HEATER=heater_bed TARGET=60`, `SAVE_CONFIG`.
6. `SCREWS_TILT_CALCULATE` with the bed hot: turn the knobs as it says.
7. Bed at printing temperature, then `BED_MESH_CALIBRATE` and `SAVE_CONFIG`. This is the saved mesh `START_PRINT` loads. Redo it only when the bed is disturbed.
8. **Extruder feed.** Nozzle at 230, mark the filament 120 mm above the extruder, run `M83` then `G1 E100 F100`, measure what is left to the mark. New `rotation_distance` = 28.571 x (120 - what is left) / 100.
9. First layer: tune Z live with the Mainsail baby-step buttons, then save it.

## Slicing for Klipper

`make slice ... FW=klipper` uses the printer preset `Creality Ender-3 V2 (0.6 mm nozzle) - Klipper`.
Its start G-code is one line, `START_PRINT BED_TEMP=.. EXTRUDER_TEMP=..`. G-code sliced for the
old firmware must not be run under Klipper, and the other way round.

## Later

- Pressure advance (`pressure_advance` in `printer.cfg`): the real cure for stringing and corner blobs on a Bowden.
- Input shaping, then raise `max_accel`.
- `tools/printlab.py snapshot` reads the old firmware over USB and does not apply to Klipper.
