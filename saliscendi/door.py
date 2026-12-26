"""The whole door: how many tiles, and a frame cut from stock lumber with crosscuts only. Units are mm.

Two layouts share one frame: slides over a 30 x 40 in painting canvas (the one being built), or slides all the way down.
Both faces are seen. The lattice sits in the middle of the frame's depth, and two canvases stand back to back, so each
face shows a painting and nobody sees a stretcher bar.
"""
import cell

COLS = 10                                 # cells across; even, because a tile is 2 x 2
STILE, FRAME_DEEP = 19.0, 38.0            # stiles: 1x2 boards (19 x 38) on edge
TOP_RAIL, MID_RAIL, BOTTOM_RAIL = 38.0, 38.0, 89.0   # top and mid: 2x2 (38 x 38). bottom: a 2x4 lying on its edge
CANVAS = (762.0, 1016.0)                  # 30 x 40 in stretched canvas, upright
CANVAS_DEEP, CANVASES = 19.0, 2           # 3/4 in deep, two back to back (the owner's choice); the depth is assumed
ROWS = {"tela": 8, "finestra": 22}        # tela: window over the canvas. finestra: all window
ROD_Y = (cell.REAR_Y1 + cell.REAR_Y0 - cell.PITCH) / 2   # rod height above a row line: the middle of the rear rib
ROD_INTO_STILE = 12.0                     # leaves 7 mm of the 19 mm stile outside the hole
REVEAL = (FRAME_DEEP - cell.DEPTH) / 2    # the frame stands this far proud of the lattice on each face
ROD_FROM_FRONT = REVEAL + cell.ROD_Z            # rod centre behind the frame's front face
HINGES = {"count": 2, "leaf_in": 3.5, "corners": "square"}   # the owner's door frame: two 3.5 x 1 in cutouts, heights not yet measured


def facts(layout):
    rows, canvas = ROWS[layout], layout == "tela"
    wide, tall = COLS * cell.PITCH, rows * cell.PITCH
    between = max(wide, CANVAS[0]) if canvas else wide           # the canvas is 2 mm wider than ten cells
    lattice_from = BOTTOM_RAIL + (CANVAS[1] + MID_RAIL if canvas else 0)
    door_w, door_h = between + 2 * STILE, lattice_from + tall + TOP_RAIL
    row_line = lattice_from - cell.SEAM_Y                        # a tile's bottom edge is half a web above its row line
    cuts = {"stiles (2), 1x2": [STILE, FRAME_DEEP, door_h], "top rail, 2x2": [TOP_RAIL, FRAME_DEEP, between], "bottom rail, 2x4": [BOTTOM_RAIL, FRAME_DEEP, between]}
    if canvas:
        cuts["mid rail, 2x2"] = [MID_RAIL, FRAME_DEEP, between]
    cuts["1/4 in rods (%d)" % (rows // 2)] = between + 2 * ROD_INTO_STILE
    return {
        "cells": COLS * rows, "tiles": COLS * rows // 4, "keys": (COLS // 2) * (rows // 2 - 1) * 2 + (rows // 2) * (COLS // 2 - 1) * 2,
        "lattice_mm": [wide, tall], "lattice_from_mm": lattice_from, "row_line_mm": row_line, "between_stiles_mm": between,
        "door_mm": [door_w, door_h], "door_in": [round(door_w / 25.4, 1), round(door_h / 25.4, 1)],
        "canvas_mm": list(CANVAS) if canvas else None, "cut_list_mm": cuts, "hinges": HINGES,
        "rod_holes": {"diameter_mm": 7.0, "depth_mm": ROD_INTO_STILE, "from_front_face_mm": ROD_FROM_FRONT,
                      "heights_from_door_bottom_mm": [round(row_line + (2 * i + 1) * cell.PITCH + ROD_Y, 1) for i in range(rows // 2)]},
    }
