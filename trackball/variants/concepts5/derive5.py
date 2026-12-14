"""Load-derived structure for the concepts5 body: 3-D density topology optimisation (SIMP).

Minimises the summed compliance of the load cases in common5.load_cases() on a 1.2 mm
voxel grid that covers both printed parts.

  * design domain   = plan envelope, desk to LIMB_TOP_LAYERS above the joint, minus every keep-out
  * forced solid    = bearing nodes, screw bosses, lens hood, key anchors (top);
                      board floor, pocket wall, foot pads, palm docks (bottom)
  * supports        = the four foot pads, fixed
  * the joint       = the two parts share vertical movement everywhere on the joint plane
                      (they rest on each other) but share sideways movement only round the
                      two clamp screws; so sideways loads must find their way to a screw
  * print rules     = bottom: one plan extruded desk to joint (it lies on the bed);
                      top: Langelaar's overhang filter, every voxel needs solid below it or
                      below one of its four neighbours (45 degrees), bed = joint plane;
                      density filter radius sets the smallest limb

Writes derive5-result.npz (density field + grid + masks) and prints the load cases,
the convergence and the deflections.   Run: python3 -I derive5.py   (VF and RMIN in the environment override the volume fraction and filter radius)
VARIANT=zampe python3 -I derive5.py derives the resolved stance instead (feet splayed to common5.FEET, the pinch reacted
by the fingers on the 3 o'clock root) and writes derive5-zampe.npz; without VARIANT the engineer's result is reproduced.
Needs pypardiso (pip install pypardiso) besides the packages the other scripts use; about 10 minutes.
"""
import os, sys, time, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla, scipy.ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pypardiso
from common5 import *

VOLUME_FRACTION = float(os.environ.get("VF", "0.08"))      # share of the design domain the optimiser may fill
FILTER_RADIUS = float(os.environ.get("RMIN", "2.0"))        # voxels of 1.2 mm; limbs come out 3 voxels (3.6 mm) and wider
PENALTY, E_VOID = 3.0, 1e-4
MOVE = 0.15
ITERATIONS = int(sys.argv[1]) if len(sys.argv) > 1 else 70
PLAN_HALF_X, PLAN_HALF_Y, PLAN_CENTRE_X, PLAN_CORNER = 38.0, 34.5 + VOXEL * GRID_MARGIN_Y, 0.0, 14.0
FEET_HERE = FEET if VARIANT else FEET_RAW                    # VARIANT=zampe: splayed feet, the pinch reacted at the counter-grip, result in derive5-zampe.npz
RESULT = OUT5 + "/derive5-%s.npz" % (VARIANT or "result")
SCREW_GRIP_RADIUS = 4.2                                      # the parts move together sideways within this radius of a screw
AM_P, AM_EPS = 40.0, 1e-4


# ------------------------------------------------------------------ domain

def build_domain():
    xs, ys, zs = grid_axes()
    zones = keep_outs()
    solids = required_solids(zones)
    blocked = np.zeros((NX, NY, NZ), bool)
    for name, zone in zones.items():
        blocked |= occupancy(zone, xs, ys, zs)
    blocked |= occupancy(Manifold.sphere(BALL_RADIUS + LIMB_BALL_CLEARANCE, 128).translate([0, 0, BALL_CENTRE_Z]), xs, ys, zs)
    forced = np.zeros((NX, NY, NZ), bool)
    labels = {}
    for name, solid in solids.items():
        mask = occupancy(solid, xs, ys, zs)
        forced |= mask; labels[name] = mask
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    qx, qy = np.abs(gx - PLAN_CENTRE_X) - (PLAN_HALF_X - PLAN_CORNER), np.abs(gy) - (PLAN_HALF_Y - PLAN_CORNER)
    envelope = (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - PLAN_CORNER) < 0
    top = np.zeros(NZ, bool); top[NZ_BOTTOM:] = True
    blocked[:, :, top] |= ~envelope[:, :, None]
    blocked[:, :, NZ_BOTTOM + LIMB_TOP_LAYERS:] = True
    blocked &= ~forced                                       # the required solids were already cut by the keep-outs
    # bottom part: board pocket, its wall and floor, feet, palm docks
    pocket_plan, usb_plan, tray_outer = tray_plans()
    usb = plan_mask(usb_plan, xs, ys)
    in_wall = plan_mask(pocket_plan.offset(POCKET_WALL, JoinType.Round, 2.0, 32), xs, ys) & ~plan_mask(pocket_plan, xs, ys) & ~usb
    in_pocket = plan_mask(pocket_plan, xs, ys) | usb
    pads = np.zeros((NX, NY), bool)
    for fx, fy in FEET_HERE:
        pads |= np.hypot(gx - fx, gy - fy) < FOOT_PAD_RADIUS
    docks = np.zeros((NX, NY), bool)
    for dx, dy in PALM_DOCKS:
        docks |= np.hypot(gx - dx, gy - dy) < 4.0
    bottom_blocked = np.zeros((NX, NY, NZ_BOTTOM), bool)
    bottom_forced = np.zeros((NX, NY, NZ_BOTTOM), bool)
    bottom_blocked[:] = ~(envelope | pads | docks)[:, :, None]
    bottom_blocked[in_pocket, FLOOR_LAYERS:] = True
    bottom_forced[in_pocket, :FLOOR_LAYERS] = True
    bottom_forced[in_wall | pads | docks, :] = True
    for sx, sy in screw_points():
        hole = np.hypot(gx - sx, gy - sy) < 1.3
        bottom_blocked[hole, :] = True; bottom_forced[hole, :] = False
    blocked[:, :, :NZ_BOTTOM] = bottom_blocked
    forced[:, :, :NZ_BOTTOM] = bottom_forced & ~bottom_blocked
    labels.update({"board floor": np.pad(bottom_forced & in_pocket[:, :, None], ((0, 0), (0, 0), (0, NZ_TOP))), "pocket wall": np.pad(bottom_forced & in_wall[:, :, None], ((0, 0), (0, 0), (0, NZ_TOP))), "foot pads": np.pad(bottom_forced & pads[:, :, None], ((0, 0), (0, 0), (0, NZ_TOP)))})
    design = ~blocked & ~forced
    return dict(xs=xs, ys=ys, zs=zs, blocked=blocked, forced=forced, design=design, labels=labels, pads=pads, envelope=envelope, in_pocket=in_pocket)


# ------------------------------------------------------------------ finite elements

LOCAL = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]])


def brick_stiffness(size, poisson):
    """24 x 24 stiffness of a cube of unit modulus, 2 x 2 x 2 Gauss points."""
    lam, mu = poisson / ((1 + poisson) * (1 - 2 * poisson)), 1 / (2 * (1 + poisson))
    C = np.zeros((6, 6)); C[:3, :3] = lam; C[np.arange(3), np.arange(3)] += 2 * mu; C[np.arange(3, 6), np.arange(3, 6)] = mu
    K = np.zeros((24, 24))
    signs = 2 * LOCAL - 1
    for gp in np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T / np.sqrt(3):
        dN = np.array([[signs[a, d] * np.prod([1 + signs[a, o] * gp[o] for o in range(3) if o != d]) / 8 for d in range(3)] for a in range(8)]) * 2 / size
        B = np.zeros((6, 24))
        for a in range(8):
            B[0, 3 * a], B[1, 3 * a + 1], B[2, 3 * a + 2] = dN[a]
            B[3, 3 * a], B[3, 3 * a + 1] = dN[a, 1], dN[a, 0]
            B[4, 3 * a + 1], B[4, 3 * a + 2] = dN[a, 2], dN[a, 1]
            B[5, 3 * a], B[5, 3 * a + 2] = dN[a, 2], dN[a, 0]
        K += B.T @ C @ B * (size / 2) ** 3
    return K


class Model:
    """Voxel mesh over the active elements, with the joint plane doubled so the parts can slide on each other."""

    def __init__(self, domain):
        self.domain = domain
        active = ~domain["blocked"]
        self.active = active
        self.elements = np.argwhere(active)
        plane = (NX + 1) * (NY + 1)
        base = lambda i, j, k: (i * (NY + 1) + j) * (NZ + 1) + k
        twin = lambda i, j: plane * (NZ + 1) + i * (NY + 1) + j
        i, j, k = self.elements.T
        nodes = np.empty((len(i), 8), np.int64)
        for a, (di, dj, dk) in enumerate(LOCAL):
            n = base(i + di, j + dj, k + dk)
            if dk == 0:
                n = np.where(k == NZ_BOTTOM, twin(i + di, j + dj), n)
            nodes[:, a] = n
        total = plane * (NZ + 2)
        dof = np.arange(3 * total).reshape(total, 3)
        # joint: top twin nodes share z with the bottom nodes; share x, y only near a screw
        ii, jj = np.meshgrid(np.arange(NX + 1), np.arange(NY + 1), indexing="ij")
        px, py = GRID_X0 + VOXEL * ii, GRID_Y0 + VOXEL * jj
        gripped = np.zeros(ii.shape, bool)
        for sx, sy in screw_points():
            gripped |= np.hypot(px - sx, py - sy) < SCREW_GRIP_RADIUS
        lower, upper = base(ii, jj, NZ_BOTTOM), twin(ii, jj)
        dof[upper, 2] = dof[lower, 2]
        dof[upper[gripped], 0], dof[upper[gripped], 1] = dof[lower[gripped], 0], dof[lower[gripped], 1]
        self.gripped = gripped
        # supports: desk-level nodes under the foot pads
        fixed = np.zeros(3 * total, bool)
        pad_nodes = np.zeros((NX + 1, NY + 1), bool)
        for fx, fy in FEET_HERE:
            pad_nodes |= np.hypot(px - fx, py - fy) < FOOT_RADIUS
        fixed[dof[base(ii[pad_nodes], jj[pad_nodes], 0)].ravel()] = True
        edof = dof[nodes].reshape(len(i), 24)
        used = np.zeros(3 * total, bool); used[edof.ravel()] = True
        free = used & ~fixed
        number = np.full(3 * total + 1, -1, np.int64); number[:-1][free] = np.arange(free.sum())
        self.edof = number[edof]                               # reduced numbering, -1 = fixed
        self.n = int(free.sum())
        self.node_dof = number[dof]                            # [node, 3]
        self.base, self.twin = base, twin
        self.KE = brick_stiffness(VOXEL, POISSON)
        rows, cols = np.repeat(self.edof, 24, axis=1), np.tile(self.edof, (1, 24))
        self.keep = (rows >= 0) & (cols >= 0)
        self.rows, self.cols = rows[self.keep], cols[self.keep]
        node_xyz = np.zeros((total, 3))
        ni, nj, nk = np.meshgrid(np.arange(NX + 1), np.arange(NY + 1), np.arange(NZ + 1), indexing="ij")
        node_xyz[base(ni, nj, nk).ravel()] = np.column_stack([GRID_X0 + VOXEL * ni.ravel(), GRID_Y0 + VOXEL * nj.ravel(), DESK_Z + VOXEL * nk.ravel()])
        node_xyz[twin(ii, jj).ravel()] = np.column_stack([px.ravel(), py.ravel(), np.full(px.size, PARTING_Z)])
        self.node_xyz = node_xyz

    def stiffness(self, density):
        modulus = E_PRINTED * (E_VOID + (1 - E_VOID) * density[self.active] ** PENALTY)
        values = (modulus[:, None] * self.KE.ravel()[None, :])[self.keep]
        return sp.coo_matrix((values, (self.rows, self.cols)), shape=(self.n, self.n)).tocsr()

    def solve(self, density, forces):
        """Direct solve (MKL Pardiso) of all load cases; returns the displacements, one column per case."""
        return pypardiso.spsolve(self.stiffness(density), forces)

    def force_vector(self, items):
        """Spread each load over the solid's mesh nodes within its radius."""
        f = np.zeros(self.n)
        solid_nodes = self.solid_node_mask
        for point, force, radius, part in items:
            distance = np.linalg.norm(self.node_xyz - np.asarray(point, float), axis=1)
            near = solid_nodes & (distance < radius) & (self.node_part == part)
            assert near.any(), "no solid near load at %s" % (point,)
            for axis in range(3):
                ids = self.node_dof[near, axis]; ids = ids[ids >= 0]
                np.add.at(f, ids, force[axis] / near.sum())
        return f

    def mark_solid_nodes(self, forced):
        total = len(self.node_xyz)
        mask = np.zeros(total, bool); part = np.full(total, "", dtype=object)
        sel = forced[self.active]
        i, j, k = self.elements[sel].T
        for di, dj, dk in LOCAL:
            n = self.base(i + di, j + dj, k + dk)
            if dk == 0:
                n = np.where(k == NZ_BOTTOM, self.twin(i + di, j + dj), n)
            mask[n] = True
            part[n] = np.where(k >= NZ_BOTTOM, "top", "bottom")
        self.solid_node_mask, self.node_part = mask, part

    def element_energy(self, U, by_case=False):
        """u_e^T KE u_e per active element (unit modulus), summed over the load cases or one column per case."""
        padded = np.vstack([U, np.zeros((1, U.shape[1]))])
        energy = np.zeros((len(self.elements), U.shape[1]))
        for c in range(U.shape[1]):
            ue = padded[self.edof, c]
            energy[:, c] = np.einsum("ei,ij,ej->e", ue, self.KE, ue)
        return energy if by_case else energy.sum(axis=1)


# ------------------------------------------------------------------ filters

def cone(radius):
    r = int(np.ceil(radius))
    g = np.mgrid[-r:r + 1, -r:r + 1, -r:r + 1]
    return np.maximum(0, radius - np.sqrt((g ** 2).sum(0)))


def smooth_min_am(a, b):
    return 0.5 * (a + b - np.sqrt((a - b) ** 2 + AM_EPS)) + 0.5 * np.sqrt(AM_EPS)


def neighbours_below(layer):
    p = np.pad(layer, 1)
    return np.stack([p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])


AM_Q = AM_P + np.log(5) / np.log(0.5)


def overhang_forward(x, forced, blocked):
    """Printable density: a voxel can be no denser than the best-supported of the five voxels under it. Layer 0 is on the bed."""
    out = np.empty_like(x); keeps = [None]
    out[:, :, 0] = np.where(forced[:, :, 0], 1.0, np.where(blocked[:, :, 0], 0.0, x[:, :, 0]))
    for k in range(1, x.shape[2]):
        c = neighbours_below(out[:, :, k - 1])
        keep = np.sum(c ** AM_P, axis=0) ** (1 / AM_Q)
        keeps.append(keep)
        out[:, :, k] = np.where(forced[:, :, k], 1.0, np.where(blocked[:, :, k], 0.0, smooth_min_am(x[:, :, k], keep)))
    return out, keeps


def overhang_backward(g, x, out, keeps, forced, blocked):
    """Chain rule of overhang_forward: gradient with respect to x given the gradient g with respect to the printable density."""
    dx = np.zeros_like(x)
    free = ~(forced | blocked)
    lam = g[:, :, -1] * free[:, :, -1]
    for k in range(x.shape[2] - 1, 0, -1):
        a, b = x[:, :, k], keeps[k]
        root = np.sqrt((a - b) ** 2 + AM_EPS)
        dx[:, :, k] = lam * 0.5 * (1 - (a - b) / root)
        dkeep = lam * 0.5 * (1 + (a - b) / root)
        c = neighbours_below(out[:, :, k - 1])
        total = np.sum(c ** AM_P, axis=0) + 1e-300
        dc = dkeep[None] * (AM_P / AM_Q) * total ** (1 / AM_Q - 1) * c ** (AM_P - 1)
        back = np.pad(np.zeros_like(a), 1)
        back[1:-1, 1:-1] += dc[0]; back[:-2, 1:-1] += dc[1]; back[2:, 1:-1] += dc[2]; back[1:-1, :-2] += dc[3]; back[1:-1, 2:] += dc[4]
        lam = (g[:, :, k - 1] + back[1:-1, 1:-1]) * free[:, :, k - 1]
    dx[:, :, 0] = lam
    return dx


class Chain:
    """Design variables -> filtered -> printable densities, and the gradients back."""

    def __init__(self, domain):
        self.design, self.forced, self.blocked = domain["design"], domain["forced"], domain["blocked"]
        self.kernel = cone(FILTER_RADIUS)
        self.weight = np.maximum(ndi.convolve(self.design.astype(float), self.kernel, mode="constant"), 1e-9)
        self.bottom_columns = self.design[:, :, :NZ_BOTTOM].all(axis=2)

    def tie_bottom(self, field, how):
        """Bottom part is one plan extruded: every column of the bottom carries one value."""
        block = field[:, :, :NZ_BOTTOM]
        value = block.mean(axis=2) if how == "mean" else block.sum(axis=2) / NZ_BOTTOM
        block[self.bottom_columns] = value[self.bottom_columns][:, None]
        partial = self.design[:, :, :NZ_BOTTOM] & ~self.bottom_columns[:, :, None]
        block[partial] = 0.0
        return field

    def forward(self, x):
        x = self.tie_bottom(x.copy(), "mean")
        filtered = ndi.convolve(x * self.design, self.kernel, mode="constant") / self.weight
        filtered = np.where(self.design, filtered, 0.0)
        printable = np.where(self.forced, 1.0, np.where(self.blocked, 0.0, filtered))
        top, keeps = overhang_forward(filtered[:, :, NZ_BOTTOM:], self.forced[:, :, NZ_BOTTOM:], self.blocked[:, :, NZ_BOTTOM:])
        printable[:, :, NZ_BOTTOM:] = top
        self.cache = (filtered, top, keeps)
        return printable

    def backward(self, g):
        filtered, top, keeps = self.cache
        g = np.where(self.design, g, 0.0)
        g[:, :, NZ_BOTTOM:] = overhang_backward(g[:, :, NZ_BOTTOM:], filtered[:, :, NZ_BOTTOM:], top, keeps, self.forced[:, :, NZ_BOTTOM:], self.blocked[:, :, NZ_BOTTOM:])
        g = np.where(self.design, g, 0.0)
        out = ndi.convolve(g / self.weight, self.kernel, mode="constant") * self.design
        return self.tie_bottom(out, "sum")


# ------------------------------------------------------------------ run

def report_deflections(model, U, names, cases):
    print("deflection where each load is applied, E = %.0f MPa:" % E_PRINTED)
    for c, name in enumerate(names):
        worst = 0.0
        for point, force, radius, part in cases[name]:
            distance = np.linalg.norm(model.node_xyz - np.asarray(point, float), axis=1)
            near = model.solid_node_mask & (distance < radius) & (model.node_part == part)
            ids = model.node_dof[near]; ids = ids[(ids >= 0).all(axis=1)]
            worst = max(worst, float(np.linalg.norm(U[ids, c], axis=1).max()))
        print("   %-48s largest movement %.4f mm" % (name, worst))


def report_limbs(domain, model, binary, by_case, names):
    """Lists each connected piece of derived material (not the required solids) with the load cases that strain it most."""
    derived = (binary > 0.5) & domain["design"]
    labels = np.zeros(binary.shape, np.int32)
    count = 0
    for part, (k0, k1) in (("bottom", (0, NZ_BOTTOM)), ("top", (NZ_BOTTOM, NZ))):
        found, n = ndi.label(derived[:, :, k0:k1])
        labels[:, :, k0:k1] = np.where(found > 0, found + count, 0)
        count += n
    case_energy = np.zeros(binary.shape + (len(names),)); case_energy[model.active] = by_case
    total = case_energy[binary > 0.5].sum(axis=0)
    xs, ys, zs = domain["xs"], domain["ys"], domain["zs"]
    print("derived limbs (connected pieces of optimiser material, required solids excluded); strain share = this limb's part of all strain energy in a load case:")
    rows = []
    for limb in range(1, count + 1):
        cells = labels == limb
        if cells.sum() < 12:
            continue
        i, j, k = np.nonzero(cells)
        share = case_energy[cells].sum(axis=0) / total
        best = np.argsort(-share)[:2]
        plan_area = cells.any(axis=2).sum() * VOXEL**2
        rows.append((-cells.sum(), "   limb %2d (%s) | %5.2f cm3 | x %5.1f..%5.1f, y %5.1f..%5.1f, z %5.1f..%5.1f | plan area %4.0f mm2 | works hardest for: %s" % (limb, "top" if k.min() >= NZ_BOTTOM else "bottom", cells.sum() * VOXEL**3 / 1000, xs[i.min()], xs[i.max()], ys[j.min()], ys[j.max()], zs[k.min()] - VOXEL / 2, zs[k.max()] + VOXEL / 2, plan_area, "; ".join("%s (%.0f %%)" % (names[b].split(":")[0], 100 * share[b]) for b in best))))
    for _, text in sorted(rows):
        print(text)
    return labels


def main():
    start = time.time()
    domain = build_domain()
    design = domain["design"]
    print("grid %d x %d x %d voxels of %.3f mm | active %d | design %d (%.1f cm3) | forced solid %d (%.1f cm3)" % (NX, NY, NZ, VOXEL, (~domain["blocked"]).sum(), design.sum(), design.sum() * VOXEL**3 / 1000, domain["forced"].sum(), domain["forced"].sum() * VOXEL**3 / 1000))
    model = Model(domain)
    model.mark_solid_nodes(domain["forced"])
    cases = load_cases(with_grip=bool(VARIANT))
    names = list(cases)
    F = np.column_stack([model.force_vector(cases[name]) for name in names])
    print("unknowns %d | load cases:" % model.n)
    for name in names:
        print("   %-48s %s" % (name, "; ".join("%s N at (%.0f, %.0f, %.0f) on the %s" % (np.round(force, 2).tolist(), point[0], point[1], point[2], part) for point, force, _, part in cases[name])))
    chain = Chain(domain)
    x = np.where(design, VOLUME_FRACTION, 0.0)
    history = []
    for iteration in range(ITERATIONS):
        density = chain.forward(x)
        U = model.solve(density, F)
        compliances = np.einsum("ic,ic->c", F, U)
        energy = np.zeros(density.shape); energy[model.active] = model.element_energy(U)
        dc = -PENALTY * (1 - E_VOID) * E_PRINTED * density ** (PENALTY - 1) * energy
        dc = chain.backward(dc)
        dv = chain.backward(np.ones(density.shape))
        low, high = 0.0, 1e9
        dcd, dvd, xd = np.minimum(dc[design], 0.0), np.maximum(dv[design], 1e-9), x[design]
        while (high - low) / (high + low + 1e-30) > 1e-4:
            mid = 0.5 * (low + high)
            trial = np.clip(xd * np.sqrt(-dcd / dvd / mid), np.maximum(xd - MOVE, 0.0), np.minimum(xd + MOVE, 1.0))
            candidate = x.copy(); candidate[design] = trial
            if chain.forward(candidate)[design].mean() > VOLUME_FRACTION:
                low = mid
            else:
                high = mid
        change = float(np.abs(trial - xd).max())
        x = candidate
        grey = float(4 * (density[design] * (1 - density[design])).mean())
        history.append((iteration, compliances.sum(), density[design].mean(), grey, change))
        print("it %3d | compliance sum %.5f N.mm | volume %.3f | grey %.2f | change %.3f | %.0f s" % (iteration, compliances.sum(), density[design].mean(), grey, change, time.time() - start), flush=True)
        if iteration > 30 and change < 0.01:
            break
    density = chain.forward(x)
    U = model.solve(density, F)
    print("final grey field:")
    report_deflections(model, U, names, cases)
    binary = np.where(domain["forced"], 1.0, np.where(design & (density > 0.5), 1.0, 0.0))
    Ub = model.solve(binary, F)
    print("thresholded at 0.5 (volume %.3f of the design domain, %.1f cm3 of limbs):" % (binary[design].mean(), binary[design].sum() * VOXEL**3 / 1000))
    report_deflections(model, Ub, names, cases)
    by_case = model.element_energy(Ub, by_case=True)
    energy = np.zeros(density.shape); energy[model.active] = by_case.sum(axis=1)
    limb_labels = report_limbs(domain, model, binary, by_case, names)
    np.savez_compressed(RESULT, density=density.astype(np.float32), binary=binary.astype(bool), design=design, forced=domain["forced"], blocked=domain["blocked"], strain_energy=(E_PRINTED * binary * energy).astype(np.float32), limb_labels=limb_labels.astype(np.int16), xs=domain["xs"], ys=domain["ys"], zs=domain["zs"], voxel=VOXEL, nz_bottom=NZ_BOTTOM, compliance=np.einsum("ic,ic->c", F, Ub), case_names=np.array(names), history=np.array(history), volume_fraction=VOLUME_FRACTION, filter_radius=FILTER_RADIUS, **{"label_" + key.replace(" ", "_"): value for key, value in domain["labels"].items()})
    print("wrote %s | %.0f s" % (os.path.basename(RESULT), time.time() - start))


if __name__ == "__main__":
    main()
