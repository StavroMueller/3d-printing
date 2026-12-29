"""Porta: the door the film-strip top is built into, and the zone the three engineers' parts share. Units are mm.

The owner's decisions of 2026-12-29: a bought flush hollow-core slab, no canvases. The film panel is a small wood
frame set in a window cut through the slab and held by lattice strip on both faces. curva/curva.py, presa/parti.py
and luce/pinna.py all take the zone, the strip count and the strip and fin positions from here.

Zone coordinates, used by all three: x to the right from the inner face of the frame's left side as you face the door,
y up from the top of the frame's bottom rail, z towards you from the middle of the door's thickness.
"""

# --- The slab: Steves & Sons flush hollow-core, as bought --------------------------------------------
SLAB_W, SLAB_H = 813.0, 2032.0      # 32 x 80 in., actual
SLAB_T = 35.0                       # 1-3/8 in. thick
SLAB_EDGE = 25.0                    # about this much solid wood round the slab's edge (not measured); the rest is hollow
KEEP_FROM_EDGE = 60.0               # the window stays at least this far from any edge of the slab

# --- The strips ---------------------------------------------------------------------------------------
STRIPS = 7                          # whole rolls of 120 film, side by side
PITCH = 84.0                        # strip to strip; a fin stands on every line between two strips
FIRST_STRIP = 45.0                  # centre of the first strip from the frame's side

# --- The zone: the clear opening inside the frame -----------------------------------------------------
ZONE_W = 2 * FIRST_STRIP + (STRIPS - 1) * PITCH     # 594 between the frame's sides
ZONE_H = 826.5                      # between the frame's rails; unchanged from the nine-strip study, so the fins did not change

# --- The frame: stock lumber, crosscuts only ----------------------------------------------------------
SIDE = 19.0                         # the two sides are 1x2s on edge: 19 wide
RAIL = 38.0                         # the two rails are 2x2s: 38 x 38; the combs are screwed to them
FRAME_DEEP = 38.0                   # both sections are 38 deep, through the door
HALF_DEEP = FRAME_DEEP / 2          # 19: the frame's faces
FRAME_W, FRAME_H = ZONE_W + 2 * SIDE, ZONE_H + 2 * RAIL       # 632 x 902.5 outside
PROUD = (FRAME_DEEP - SLAB_T) / 2   # the frame stands 1.5 proud of each face of the slab

# --- The window cut through the slab ------------------------------------------------------------------
WINDOW_W, WINDOW_H = 636.0, 906.0   # 2 mm of fitting room beside the frame, 1.75 above and below
BESIDE = (SLAB_W - WINDOW_W) / 2    # 88.5 of door left on each side of the window
WINDOW_TOP = 100.0                  # from the slab's top edge down to the window. Not 300: see latch_room()

# --- The trim: lattice strip on both faces, screwed to the frame, lapping onto the door's skin --------
LATTICE_T, LATTICE_W = 6.35, 35.0   # 1/4 x 1-3/8 in. lattice
LAP_ON_SKIN = LATTICE_W - SIDE - (WINDOW_W - FRAME_W) / 2     # 14: a strip is flush with the frame's inner face on the sides

# --- A knob or latch, which the slab does not have yet ------------------------------------------------
BACKSET, BORE, ROSE = 60.3, 54.0, 66.0   # a usual 2-3/8 in. backset, 2-1/8 in. bore and a rose about 66 across (assumed)


def strip_x():
    """Centre line of each strip, left to right."""
    return [FIRST_STRIP + PITCH * i for i in range(STRIPS)]


def fin_x():
    """Centre line of each fin: one on every line between two strips."""
    return [FIRST_STRIP + PITCH * (i + 0.5) for i in range(STRIPS - 1)]


def window():
    """The window in zone coordinates: (x0, y0, x1, y1)."""
    side, end = (WINDOW_W - ZONE_W) / 2, (WINDOW_H - ZONE_H) / 2
    return -side, -end, ZONE_W + side, ZONE_H + end


def slab():
    """The slab in zone coordinates: (x0, y0, x1, y1)."""
    x0, _, x1, y1 = window()
    return x0 - BESIDE, y1 + WINDOW_TOP - SLAB_H, x1 + BESIDE, y1 + WINDOW_TOP


HINGE_TO_ZONE = -slab()[0]          # from the slab's hinge edge to the zone's x = 0: 109.5


def latch_room():
    """Why the window is high. A knob's bore reaches BACKSET + BORE / 2 = 87.3 from the slab's edge and the window
    starts at 88.5, so a knob cannot sit beside the window: it must be below the trim. Returns the highest a knob's
    centre can be above the slab's bottom edge, and the height of the zone's middle above that edge."""
    below_window = SLAB_H - WINDOW_TOP - WINDOW_H
    return below_window - LAP_ON_SKIN - ROSE / 2, below_window + WINDOW_H / 2


def wood():
    """The cut list: (what, stock, count, length). Crosscuts only."""
    trim_w, trim_h = WINDOW_W + 2 * LAP_ON_SKIN, WINDOW_H + 2 * LAP_ON_SKIN
    return [("frame side", "1x2 (19 x 38)", 2, FRAME_H),
            ("frame rail, between the sides", "2x2 (38 x 38)", 2, ZONE_W),
            ("trim, top and bottom, both faces", "1/4 x 1-3/8 in. lattice", 4, trim_w),
            ("trim, sides, between those, both faces", "1/4 x 1-3/8 in. lattice", 4, trim_h - 2 * LATTICE_W)]


def boxes():
    """The door as boxes in zone coordinates, for drawings and clash checks: (low corner, high corner, kind).
    Kinds: 'slab' (four pieces round the window), 'frame', 'trim'."""
    (wx0, wy0, wx1, wy1), (sx0, sy0, sx1, sy1) = window(), slab()
    half, d = SLAB_T / 2, HALF_DEEP
    out = [((sx0, sy0, -half), (wx0, sy1, half), "slab"), ((wx1, sy0, -half), (sx1, sy1, half), "slab"),
           ((wx0, sy0, -half), (wx1, wy0, half), "slab"), ((wx0, wy1, -half), (wx1, sy1, half), "slab"),
           ((-SIDE, -RAIL, -d), (0, ZONE_H + RAIL, d), "frame"), ((ZONE_W, -RAIL, -d), (ZONE_W + SIDE, ZONE_H + RAIL, d), "frame"),
           ((0, -RAIL, -d), (ZONE_W, 0, d), "frame"), ((0, ZONE_H, -d), (ZONE_W, ZONE_H + RAIL, d), "frame")]
    tx0, ty0, tx1, ty1 = wx0 - LAP_ON_SKIN, wy0 - LAP_ON_SKIN, wx1 + LAP_ON_SKIN, wy1 + LAP_ON_SKIN
    for z0, z1 in ((d, d + LATTICE_T), (-d - LATTICE_T, -d)):
        out += [((tx0, ty0, z0), (tx1, ty0 + LATTICE_W, z1), "trim"), ((tx0, ty1 - LATTICE_W, z0), (tx1, ty1, z1), "trim"),
                ((tx0, ty0 + LATTICE_W, z0), (tx0 + LATTICE_W, ty1 - LATTICE_W, z1), "trim"),
                ((tx1 - LATTICE_W, ty0 + LATTICE_W, z0), (tx1, ty1 - LATTICE_W, z1), "trim")]
    return out
