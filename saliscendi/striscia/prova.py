"""The first test plate for the film-strip top: everything needed to hang ONE strip.

Two cradles (one goes up as the hook, one down as the float), two spools and three grip rollers (one spare:
they are 2.6 mm pins). Parts come from the engineers' STLs as they stand; nothing is redrawn here.
Run: python3 -I -B prova.py
"""
from pathlib import Path

import trimesh

HERE = Path(__file__).parent
GAP = 8.0   # between parts on the bed, room for a 5 mm brim each


def on_bed(name: str) -> trimesh.Trimesh:
    part = trimesh.load(HERE / name)
    part.apply_translation([-part.bounds[0][0], -part.bounds[0][1], -part.bounds[0][2]])
    return part


def stacked_in_y(parts: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    y, placed = 0.0, []
    for part in parts:
        part = part.copy()
        part.apply_translation([0, y, 0])
        placed.append(part)
        y = part.bounds[1][1] + GAP
    return trimesh.util.concatenate(placed)


def plate() -> trimesh.Trimesh:
    cradle, spool, roller = on_bed("curva/curva-culla.stl"), on_bed("curva/curva-rocchetto.stl"), on_bed("presa/presa-rullo.stl")
    spools = spool.copy()
    second = spool.copy()
    second.apply_translation([spool.extents[0] + 2 * GAP, 0, 0])
    spools = trimesh.util.concatenate([spools, second])
    return stacked_in_y([cradle, cradle, spools, roller, roller, roller])

def picture() -> None:
    """Three views of the plate as it sits on the bed, and one of the parts as they go together."""
    import sys
    sys.path.insert(0, str(HERE.parents[1] / "corredo"))
    import render

    brown = (0.45, 0.30, 0.18)
    scene = [(plate(), brown, 0.3)]
    render.sheet(HERE / "striscia-proof.png", "Striscia test plate: 2 cradles, 2 spools, 3 rollers, as they sit on the bed",
                 [("from the front left", scene, -55, 30), ("from the rear right", scene, 125, 30), ("from above", scene, -90, 89)],
                 columns=3, pixel=0.12)


if __name__ == "__main__":
    mesh = plate()
    mesh.export(HERE / "striscia-proof.stl")
    print("striscia-proof: %.1f x %.1f x %.1f mm on the bed, %d pieces" % (*mesh.extents, len(mesh.split())))
    picture()
