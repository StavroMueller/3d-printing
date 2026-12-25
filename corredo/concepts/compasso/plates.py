"""Compasso print plates: every part, in the quantity needed, packed onto as few beds as possible, one filament per plate.

Run:  cd corredo && python3 -I concepts/compasso/plates.py     (writes concepts/compasso/plates/)
Reads the STLs and facts.json that compasso.py wrote; run that first after a design change.
Fewest plates is not safest: one piece letting go can spoil its whole plate.
"""
import os, sys, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import kit

OUT = os.path.join(HERE, "plates")
GAP = 4                                  # mm between neighbours
CLIP_STRIP = 10                          # mm kept clear at the bed's front and back: the owner's glass clips reach 10 mm onto the glass
NX, NY = int(kit.USABLE[0]), int(kit.USABLE[1]) - 2 * CLIP_STRIP


class Plate:
    """One bed as a 1 mm occupancy grid."""
    def __init__(self):
        self.taken, self.placed = np.zeros((NY, NX), bool), []      # placed: (label, mesh on the bed, grams)

    def spot(self, w, d):
        """Lowest-y, then lowest-x free corner for a w x d footprint, or None."""
        if w > NX or d > NY:
            return None
        s = np.zeros((NY + 1, NX + 1), int); s[1:, 1:] = self.taken.cumsum(0).cumsum(1)
        busy = s[d:, w:] - s[:-d, w:] - s[d:, :-w] + s[:-d, :-w]      # occupied cells under each candidate corner
        free = np.argwhere(busy == 0)
        return tuple(free[0]) if len(free) else None

    def try_add(self, label, mesh, grams):
        best = None
        for turn in (0.0, np.pi / 2):
            m = mesh.copy(); m.apply_transform(trimesh.transformations.rotation_matrix(turn, [0, 0, 1]))
            w, d = (int(np.ceil(e - 1e-6)) for e in m.extents[:2])
            at = self.spot(w, d)
            if at is not None and (best is None or at < best[0]):
                best = (at, m, w, d)
        if best is None:
            return False
        (y, x), m, w, d = best
        m.apply_translation([x - m.bounds[0][0], y - m.bounds[0][1], -m.bounds[0][2]])
        self.taken[max(0, y - GAP):y + d + GAP, max(0, x - GAP):x + w + GAP] = True
        self.placed.append((label, m, grams))
        return True


def pack(pieces):
    """First-fit, biggest footprint first: each piece goes on the first plate that has room."""
    plates = []
    for label, mesh, grams in sorted(pieces, key=lambda p: -p[1].extents[0] * p[1].extents[1]):
        if not any(p.try_add(label, mesh, grams) for p in plates):
            plates.append(Plate()); assert plates[-1].try_add(label, mesh, grams), label + " does not fit the bed"
    return plates


def draw(path, by_material):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plates = [(mat, i, p) for mat, ps in by_material.items() for i, p in enumerate(ps, 1)]
    cols = 4; rows = -(-len(plates) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 5.3 * rows)); axes = np.atleast_1d(axes).ravel()
    for ax in axes:
        ax.axis("off")
    for ax, (mat, i, p) in zip(axes, plates):
        ax.axis("on"); ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal"); ax.set_xlim(-5, NX + 5); ax.set_ylim(-5, NY + 5)
        ax.add_patch(plt.Rectangle((0, 0), NX, NY, fill=False, ls="--"))
        for label, m, _ in p.placed:
            (x0, y0), (x1, y1) = m.bounds[0][:2], m.bounds[1][:2]
            ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#8a63c9" if mat == "PETG" else "#58b36c", ec="black", alpha=0.8))
            if (x1 - x0) * (y1 - y0) > 150:
                ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha="center", va="center", fontsize=6, rotation=90 if y1 - y0 > 2 * (x1 - x0) else 0)
        ax.set_title("%s plate %d: %d pieces, %.0f mm tall, about %.0f g" % ("rigid" if mat == "PETG" else "TPU", i, len(p.placed), max(m.bounds[1][2] for _, m, _ in p.placed), sum(g for *_, g in p.placed)), fontsize=9)
    fig.suptitle("Compasso plates from above (dashed: the 210 x 190 mm used, clear of the glass clips; front of the printer at the bottom)", fontsize=12)
    fig.tight_layout(); fig.savefig(path, dpi=80); plt.close(fig)


def main():
    facts = json.load(open(os.path.join(HERE, "facts.json")))
    pieces = {"PETG": [], "TPU": []}
    for part in facts["parts"]:
        mesh = trimesh.load(os.path.join(HERE, part["stl"]))
        pieces[part["material"]] += [(part["part"], mesh, part.get("estimated_grams", 0.0))] * part.get("count", 1)
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        os.remove(os.path.join(OUT, old))
    packed, summary = {}, []
    for mat, items in pieces.items():
        packed[mat] = pack(items)
        for i, p in enumerate(packed[mat], 1):
            mesh = trimesh.util.concatenate([m for _, m, _ in p.placed])
            mesh.apply_translation(-np.append((mesh.bounds[0][:2] + mesh.bounds[1][:2]) / 2, 0))        # slicers centre an STL anyway
            name = "compasso-plate-%s-%d.stl" % (mat, i); mesh.export(os.path.join(OUT, name))
            labels = sorted(l for l, *_ in p.placed)
            row = dict(file=name, material=mat, pieces=len(labels), parts={l: labels.count(l) for l in dict.fromkeys(labels)},
                       footprint_mm=[round(float(e), 1) for e in mesh.extents[:2]], tallest_mm=round(float(mesh.extents[2]), 1), estimated_grams=round(sum(g for *_, g in p.placed)))
            summary.append(row); print("%-28s %2d pieces  %5.1f x %5.1f x %4.1f  about %3d g" % (name, row["pieces"], *row["footprint_mm"], row["tallest_mm"], row["estimated_grams"]))
    json.dump(summary, open(os.path.join(OUT, "plates.json"), "w"), indent=1)
    draw(os.path.join(OUT, "plates.png"), packed)
    print("%d pieces on %d plates (%d rigid, %d TPU)" % (sum(r["pieces"] for r in summary), len(summary), len(packed["PETG"]), len(packed["TPU"])))


if __name__ == "__main__":
    main()
