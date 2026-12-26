"""The whole door: how many tiles, what the 2x4 frame is cut to. Units are mm.

Two layouts share one frame: slides all the way down, or slides above a 30 x 40 in painting canvas.
"""
import cell

COLS = 10                                 # cells across; even, because a tile is 2 x 2
STILE, FRAME_DEEP = 26.0, 38.0            # a 2x4 (38 x 89) ripped into three
TOP_RAIL, MID_RAIL, BOTTOM_RAIL = 38.0, 38.0, 89.0   # top and mid: a 2x4 ripped in two. bottom: a 2x4 as it comes
CANVAS = (762.0, 1016.0)                  # 30 x 40 in stretched canvas, upright
ROWS = {"finestra": 22, "tela": 8}        # finestra: all window. tela: window over the canvas
ROD_Y = (cell.REAR_Y1 + cell.REAR_Y0 - cell.PITCH) / 2   # rod height above a row line: the middle of the rear rib
ROD_INTO_STILE = 15.0


def facts(layout):
    rows, canvas = ROWS[layout], layout == "tela"
    wide, tall = COLS * cell.PITCH, rows * cell.PITCH
    between = max(wide, CANVAS[0]) if canvas else wide           # the canvas is 2 mm wider than ten cells
    lattice_from = BOTTOM_RAIL + (CANVAS[1] + MID_RAIL if canvas else 0)
    door_w, door_h = between + 2 * STILE, lattice_from + tall + TOP_RAIL
    cuts = {"stiles (2)": [STILE, FRAME_DEEP, door_h], "top rail": [TOP_RAIL, FRAME_DEEP, between], "bottom rail": [BOTTOM_RAIL, FRAME_DEEP, between]}
    if canvas:
        cuts["mid rail"] = [MID_RAIL, FRAME_DEEP, between]
    cuts["1/4 in rods (%d)" % (rows // 2)] = between + 2 * ROD_INTO_STILE
    return {
        "cells": COLS * rows, "tiles": COLS * rows // 4, "keys": (COLS // 2) * (rows // 2 - 1) * 2 + (rows // 2) * (COLS // 2 - 1) * 2,
        "lattice_mm": [wide, tall], "lattice_from_mm": lattice_from, "between_stiles_mm": between,
        "door_mm": [door_w, door_h], "door_in": [round(door_w / 25.4, 1), round(door_h / 25.4, 1)],
        "canvas_mm": list(CANVAS) if canvas else None, "cut_list_mm": cuts,
        "rod_heights_from_door_bottom_mm": [round(lattice_from + (2 * i + 1) * cell.PITCH + ROD_Y, 1) for i in range(rows // 2)],
    }
