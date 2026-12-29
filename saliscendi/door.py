"""The whole door: how many tiles, and a frame cut from stock lumber with crosscuts only. Units are mm.

Two layouts share one frame: slides over a 30 x 40 in painting canvas (the one being built), or slides all the way down.
Both faces are seen. The lattice sits in the middle of the frame's depth, and two canvases stand back to back, so each
face shows a painting and nobody sees a stretcher bar.
"""
from dataclasses import dataclass
import cell

COLS = 10                                 # cells across; even, because a tile is 2 x 2
STILE, FRAME_DEEP = 19.0, 38.0            # stiles: 1x2 boards (19 x 38) on edge
OPENING_WIDE, OPENING_TALL = 32 * 25.4, 83 * 25.4   # measured by the owner: 32 in wide, 83 in tall
BOTTOM_2X4S = 2                           # 2x4s stacked on edge as the bottom rail; the second one takes the door to the opening's height
TOP_RAIL, MID_RAIL, BOTTOM_RAIL = 38.0, 38.0, BOTTOM_2X4S * 89.0   # top and mid: 2x2 (38 x 38)
CANVAS = (762.0, 1016.0)                  # 30 x 40 in stretched canvas, upright
CANVAS_DEEP, CANVASES = 19.0, 2           # 3/4 in deep, two back to back (the owner's choice); the depth is assumed
ROWS = {"tela": 10, "finestra": 22}       # tela: window over the canvas, sized for a 32 x 80 in opening. finestra: all window
ROD_Y = (cell.REAR_Y1 + cell.REAR_Y0 - cell.PITCH) / 2   # rod height above a row line: the middle of the rear rib
ROD_INTO_STILE = 12.0                     # leaves 7 mm of the 19 mm stile outside the hole
REVEAL = (FRAME_DEEP - cell.DEPTH) / 2    # the frame stands this far proud of the lattice on each face
ROD_FROM_FRONT = REVEAL + cell.ROD_Z            # rod centre behind the frame's front face
HINGES = {"count": 2, "leaf_in": 3.5, "corners": "square"}   # the owner's door frame: two 3.5 x 1 in cutouts, heights not yet measured


@dataclass
class Lattice:
    """What the frame needs to know about a tile design."""
    pitch_x: float
    pitch_y: float
    depth: float
    rod_y: float          # rod centre above the row line through the middle of a tile
    rod_z: float          # rod centre behind the lattice's front face
    row_line: float       # the bottom row line above the rail the lattice stands on
    keys: bool            # tiles joined by bow-tie keys
    foot: float = 0.0     # what the bottom row adds below its tiles' bodies (Specchio's ridge)


MASKED = Lattice(cell.PITCH, cell.PITCH, cell.DEPTH, ROD_Y, cell.ROD_Z, -cell.SEAM_Y, True)   # a tile's bottom edge is half a web above its row line


def facts(layout, lattice=MASKED):
    rows, canvas = ROWS[layout], layout == "tela"
    wide, tall = COLS * lattice.pitch_x, rows * lattice.pitch_y + lattice.foot
    between = max(wide, CANVAS[0]) if canvas else wide           # the canvas is 2 mm wider than ten cells
    lattice_from = BOTTOM_RAIL + (CANVAS[1] + MID_RAIL if canvas else 0)
    door_w, door_h = between + 2 * STILE, lattice_from + tall + TOP_RAIL
    row_line = lattice_from + lattice.row_line
    reveal = (FRAME_DEEP - lattice.depth) / 2
    cuts = {"stiles (2), 1x2": [STILE, FRAME_DEEP, door_h], "top rail, 2x2": [TOP_RAIL, FRAME_DEEP, between], "bottom rail, 2x4 (%d, stacked)" % BOTTOM_2X4S: [89.0, FRAME_DEEP, between]}
    if canvas:
        cuts["mid rail, 2x2"] = [MID_RAIL, FRAME_DEEP, between]
    cuts["1/4 in rods (%d)" % (rows // 2)] = between + 2 * ROD_INTO_STILE
    return {
        "cells": COLS * rows, "tiles": COLS * rows // 4,
        "keys": ((COLS // 2) * (rows // 2 - 1) * 2 + (rows // 2) * (COLS // 2 - 1) * 2) if lattice.keys else 0,
        "lattice_mm": [wide, tall], "lattice_from_mm": lattice_from, "row_line_mm": row_line, "between_stiles_mm": between,
        "door_mm": [door_w, door_h], "opening_tall_mm": round(OPENING_TALL, 1), "gap_top_and_floor_mm": round(OPENING_TALL - door_h, 1), "gap_both_sides_mm": round(OPENING_WIDE - door_w, 1), "door_in": [round(door_w / 25.4, 1), round(door_h / 25.4, 1)],
        "canvas_mm": list(CANVAS) if canvas else None, "cut_list_mm": cuts, "hinges": HINGES,
        "rod_holes": {"diameter_mm": 7.0, "depth_mm": ROD_INTO_STILE, "from_front_face_mm": round(reveal + lattice.rod_z, 1),
                      "heights_from_door_bottom_mm": [round(row_line + (2 * i + 1) * lattice.pitch_y + lattice.rod_y, 1) for i in range(rows // 2)]},
    }
