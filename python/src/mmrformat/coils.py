"""Coil systems (format mmr-coils): reading from TOML or HDF5, and expansion into magpylib sources.

TOML files hold the same tree as HDF5: tables and keys, with `format` and `version` at the top. A table node
may be written as an array of inline tables (one per row); it is turned into columns here. Nested lists are in
Julia order: the innermost list runs over the first dimension (a list of [x, y, z] points is a [3, N] array).
"""
import tomllib
from importlib import resources
from pathlib import Path

import numpy as np

from .read import FormatError, read
from .schema import _instances, _version, check_tree, parse_schema

FORMAT = "mmr-coils"


def schema(version="0.1"):
    """The coil schema bundled with this package."""
    text = resources.files("mmrformat").joinpath("schemas", f"{FORMAT}-{version}.toml").read_text(encoding="utf-8")
    return parse_schema(text)


def _rows_to_columns(s, tree):
    for node in s.nodes:
        if node.kind != "table":
            continue
        parent, last = node.path.rsplit("/", 1)
        for _, pnode in _instances(tree, parent):
            rows = pnode.get(last) if isinstance(pnode, dict) else None
            if isinstance(rows, list):
                cols = {}
                for c in node.columns:
                    if all(c.path in r for r in rows):
                        cols[c.path] = np.array([r[c.path] for r in rows])
                    elif c.default is not None and any(c.path in r for r in rows):
                        cols[c.path] = np.array([r.get(c.path, c.default) for r in rows])
                pnode[last] = cols                  # a required column missing in some rows is reported missing


def _arrays(s, node, path=""):
    """TOML lists of numbers become NumPy arrays (NumPy order: innermost list last)."""
    out = {}
    for k, v in node.items():
        p = path + "/" + k
        spec = s.node_for(p)
        if isinstance(v, dict) and not (spec is not None and spec.dtype == "toml"):
            out[k] = _arrays(s, v, p)
        elif isinstance(v, list):
            out[k] = np.array(v)
        else:
            out[k] = v
    return out


def read_coils(path, strict=True):
    """Read a coil system from a .toml or an HDF5 file; returns (tree, problems)."""
    path = Path(path)
    if path.suffix == ".toml":
        with open(path, "rb") as f:
            raw = tomllib.load(f)
        if raw.pop("format", None) != FORMAT:
            raise FormatError(f'{path}: format must be "{FORMAT}"')
        version = _version(raw.pop("version", "0"))
        s = schema()
        if version[:2] != s.version[:2]:
            raise FormatError(f"{path}: version {version} cannot be read with the schema {s.version}")
        _rows_to_columns(s, raw)
        tree, problems, _ = check_tree(s, _arrays(s, raw), version=version, decode_values=True)
        problems += _references(tree)
    else:
        f = read(path, schema(), strict=False)
        tree, problems = f.tree, f.problems + _references(f.tree)
    if strict and problems:
        raise FormatError(f"{path}: " + "; ".join(problems))
    return tree, problems


def _references(tree):
    """Checks the schema language cannot express: placements name parts, channel rows name channels and placements."""
    errs = []
    parts = set(tree.get("parts", {}))
    pl = tree.get("placements", {})
    names = list(pl.get("name", []))
    errs += [f"/placements: placement {n} given twice" for n in set(names) if names.count(n) > 1]
    errs += [f"/placements: part {p} is not in /parts" for p in set(pl.get("part", [])) if p not in parts]
    for side in ("tx", "rx"):
        g = tree.get(side, {})
        chans = set(g.get("channels", {}).get("name", []))
        c = g.get("coils", {})
        errs += [f"/{side}/coils: channel {n} is not in /{side}/channels" for n in set(c.get("channel", [])) if n not in chans]
        errs += [f"/{side}/coils: placement {n} is not in /placements" for n in set(c.get("placement", [])) if n not in names]
    return errs


# ---------------------------------------------------------------- expansion

def _rect(a, b, r, ppr):
    """Closed outline of an a × b rectangle with corner radius r, counter-clockwise seen from +z."""
    if r <= 0:
        return np.array([[a/2, -b/2], [a/2, b/2], [-a/2, b/2], [-a/2, -b/2], [a/2, -b/2]])
    n = max(int(np.ceil(ppr * np.pi / 2)), 1)
    pts = []
    for cx, cy, t0 in ((a/2 - r, b/2 - r, 0), (-a/2 + r, b/2 - r, np.pi/2),
                       (-a/2 + r, -b/2 + r, np.pi), (a/2 - r, -b/2 + r, 3*np.pi/2)):
        t = np.linspace(t0, t0 + np.pi/2, n + 1)
        pts.append(np.stack([cx + r*np.cos(t), cy + r*np.sin(t)], 1))
    p = np.vstack(pts)
    return np.vstack([p, p[:1]])


def _densify(p2, step):
    out = [p2[0]]
    for q0, q1 in zip(p2[:-1], p2[1:]):
        n = max(int(np.ceil(np.linalg.norm(q1 - q0) / step)), 1)
        out.extend(q0 + (q1 - q0) * (k / n) for k in range(1, n + 1))
    return np.array(out)


def coil_loops(part, ppr=64):
    """Layers of a coil part in its frame: list of ("circle", (diameter, z), ampere-turns) or
    ("polyline", vertices (N, 3), ampere-turns). Arcs get ppr points per radian."""
    o, w = part["outline"], part["winding"]
    nr, na = (int(v) for v in w["layers"])
    share = float(w["turns"]) / (nr * na)
    bend = float(part.get("bendRadius_m", 0.0))
    loops = []
    for i in range(nr):
        d = (i + 0.5) * w["width_m"] / nr
        for j in range(na):
            z = (j + 0.5) * w["height_m"] / na - w["height_m"] / 2
            if o["shape"] == "circle":
                loops.append(("circle", (o["diameter_m"] - 2*d, z), share))
                continue
            a, b = o["size_m"][0] - 2*d, o["size_m"][1] - 2*d
            p2 = _rect(a, b, max(o["cornerRadius_m"] - d, 0.0), ppr)
            if bend:
                p2 = _densify(p2, abs(bend) / ppr)
                y = p2[:, 1]
                p3 = np.stack([p2[:, 0], bend*np.sin(y/bend), z - bend*(1 - np.cos(y/bend))], 1)
            else:
                p3 = np.column_stack([p2, np.full(len(p2), z)])
            loops.append(("polyline", p3, share))
    return loops


def _rotation(axis, x):
    from scipy.spatial.transform import Rotation
    axis, x = np.asarray(axis, float), np.asarray(x, float)
    return Rotation.from_matrix(np.column_stack([x, np.cross(axis, x), axis]))


def part_source(part, current=1.0, ppr=64):
    """magpylib object(s) of a part in its own frame carrying `current`; None for analytic fields."""
    import magpylib as m
    t = part["type"]
    if t == "coil":
        objs = []
        for kind, g, share in coil_loops(part, ppr):
            if kind == "circle":
                objs.append(m.current.Circle(current=current*share, diameter=g[0], position=(0, 0, g[1])))
            else:
                objs.append(m.current.Polyline(current=current*share, vertices=g))
        return m.Collection(*objs)
    if t == "circle":
        return m.current.Circle(current=current*part["turns"], diameter=part["diameter_m"])
    if t == "polyline":
        return m.current.Polyline(current=current*part["turns"], vertices=part["vertices_m"])
    if t == "cuboidMagnet":
        return m.magnet.Cuboid(dimension=part["dimensions_m"], polarization=part["polarization_T"])
    if t == "cylinderMagnet":
        return m.magnet.Cylinder(dimension=(part["diameter_m"], part["height_m"]), polarization=part["polarization_T"])
    if t == "dipole":
        return m.misc.Dipole(moment=part["moment_Am2"])
    return None


def sources(tree, ppr=64):
    """One magpylib Collection per placement at unit current, in placement order (None for analytic fields)."""
    import magpylib as m
    pl = tree["placements"]
    out = []
    for k, name in enumerate(pl["name"]):
        src = part_source(tree["parts"][pl["part"][k]], 1.0, ppr)
        if src is not None:
            src = m.Collection(src)
            src.rotate(_rotation(pl["axis"][k], pl["x"][k]), anchor=(0, 0, 0)).move(pl["position_m"][k])
        out.append(src)
    return out


def field(tree, points, ppr=64):
    """B in tesla per placement at unit current: array (placements, points, 3), global coordinates."""
    import magpylib as m
    pts = np.atleast_2d(np.asarray(points, float))
    pl = tree["placements"]
    out = np.zeros((len(pl["name"]), len(pts), 3))
    for k, src in enumerate(sources(tree, ppr)):
        if src is not None:
            out[k] = m.getB(src, pts)
            continue
        part = tree["parts"][pl["part"][k]]
        R = _rotation(pl["axis"][k], pl["x"][k]).as_matrix()
        if part["type"] == "uniformField":
            out[k] = R @ np.asarray(part["field_TperA"])
        else:                                   # gradientField; stored [3, 3] in Julia order, so NumPy holds Gᵀ
            G = R @ np.asarray(part["gradient_TperAm"]).T @ R.T
            out[k] = (pts - pl["position_m"][k]) @ G.T
    return out
