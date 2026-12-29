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


if __name__ == "__main__":
    mesh = plate()
    mesh.export(HERE / "striscia-proof.stl")
    print("striscia-proof: %.1f x %.1f x %.1f mm on the bed, %d pieces" % (*mesh.extents, len(mesh.split())))
