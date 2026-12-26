"""Proves the lift-and-drop: can a slide get in, and how far must it be lifted before it can get out?

Searches every (lift, depth, tilt) of the loaded stack in a vertical section of one cell. Units are mm and degrees.
Run:  python3 -I saliscendi/swing.py            (the masked cell, cell.py)
      python3 -I saliscendi/swing.py specchio   (the cell without masks, specchio.py)
A cell is any module with section_yz(), PITCH, DEPTH, SEAT, LIP, BACK_STOP, MOUNT and STACK.
"""
import importlib, os, sys
from collections import deque
import numpy as np
from shapely import affinity, box, prepare
from shapely.geometry import Polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell

STEP_LIFT, STEP_DEPTH, STEP_TILT = 0.15, 0.2, 0.5


def section(c):
    """The printed plastic round one cell in (y, z), z = 0 at the front face, with the side flares drawn as a wall behind the stack."""
    void = Polygon(c.section_yz())
    return box(-30, 0, c.PITCH + 30, c.DEPTH).difference(void).union(box(-30, c.BACK_STOP, c.PITCH + 30, c.DEPTH))


def pose(height, thick, lift, depth, tilt, c=cell):
    """The stack's outline in (y, z): lifted, pushed in by `depth`, its foot swung `tilt` degrees toward the viewer."""
    turned = affinity.rotate(box(0, 0, height, thick), tilt, origin=(height, thick))
    turned = affinity.translate(turned, -turned.bounds[0])
    return affinity.translate(turned, c.SEAT + lift + 0.03, c.LIP + 0.03 + depth)


def free_poses(height, thick, c=cell):
    lifts = np.arange(0, 5.0, STEP_LIFT); depths = np.arange(-14, 3.0, STEP_DEPTH); tilts = np.arange(0, 20.1, STEP_TILT)
    plastic = section(c).buffer(-0.02); prepare(plastic)
    free = np.zeros((len(lifts), len(depths), len(tilts)), bool)
    for k, tilt in enumerate(tilts):                       # the foot swings out toward the viewer, the head stays in the groove
        for i, lift in enumerate(lifts):
            for j, depth in enumerate(depths):
                free[i, j, k] = not plastic.intersects(pose(height, thick, lift, depth, tilt, c))
    return lifts, depths, tilts, free


def escapes(free, depths, max_lift_index):
    """From the seated pose, can the foot reach clear air in front while the lift stays within the cap?"""
    seat = (0, int(np.argmin(abs(depths))), 0)
    assert free[seat], "the seated slide touches plastic"
    seen, todo = {seat}, deque([seat])
    while todo:
        i, j, k = todo.popleft()
        if k * STEP_TILT >= 6 and i <= 3 and depths[j] < -4:   # foot in front of the lip and dropping: it is out
            return True
        for di, dj, dk in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 0, 1), (-1, 0, 1), (0, -1, 1), (1, -1, 1), (0, 1, 1)):
            n = (i + di, j + dj, k + dk)
            if 0 <= n[0] <= max_lift_index and 0 <= n[1] < free.shape[1] and 0 <= n[2] < free.shape[2] and free[n] and n not in seen:
                seen.add(n); todo.append(n)
    return False


def lift_to_escape(height, thick, c=cell):
    """Smallest lift that frees the stack, or None if it can never go in."""
    lifts, depths, _, free = free_poses(height, thick, c)
    return next((float(lifts[cap]) for cap in range(len(lifts)) if escapes(free, depths, cap)), None)


if __name__ == "__main__":
    c = importlib.import_module(sys.argv[1]) if len(sys.argv) > 1 else cell
    for label, h, t in (("as measured", c.MOUNT, c.STACK), ("0.3 mm taller", c.MOUNT + 0.3, c.STACK), ("0.4 mm thicker", c.MOUNT, c.STACK + 0.4)):
        lift = lift_to_escape(h, t, c)
        print(f"{label:15s} {h:.1f} x {t:.1f}:", "DOES NOT GO IN" if lift is None else f"goes in; {lift:.2f} mm of lift needed to come out")
