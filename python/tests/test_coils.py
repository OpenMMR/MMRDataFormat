from pathlib import Path

import numpy as np
import pytest

import mmrdataformat as mdf
from mmrdataformat import coils

ROOT = Path(__file__).resolve().parents[2]
MU0 = 4e-7 * np.pi


def system(parts, placements):
    """A coil tree as read_coils returns it (columns as arrays)."""
    cols = {k: np.array([p[k] for p in placements]) for k in placements[0]}
    return {"parts": parts, "placements": cols}


def test_examples_valid():
    for f in sorted((ROOT / "examples").glob("*.coils.toml")):
        tree, problems = coils.read_coils(f, strict=False)
        assert problems == [], f


def test_bundled_schemas_are_published_schemas():
    published = sorted(p.name for p in (ROOT / "schema").glob("*.toml"))
    assert published == sorted(p.name for p in (ROOT / "python" / "src" / "mmrdataformat" / "schemas").glob("*.toml"))
    for name in published:
        format, version = name[:-5].rsplit("-", 1)
        assert mdf.bundled_schema(format, version).text == (ROOT / "schema" / name).read_text(encoding="utf-8")


def test_measured_value_in_one_row():
    tree, _ = coils.read_coils(ROOT / "examples" / "saddle.coils.toml")
    r = tree["placements"]["resistance_Ohm"]
    assert r[0] == 1.62 and np.isnan(r[1:]).all()


def test_references(tmp_path):
    text = (ROOT / "examples" / "array4.coils.toml").read_text().replace('part = "square", position_m = [0.0135, 0.0135',
                                                                        'part = "round", position_m = [0.0135, 0.0135')
    p = tmp_path / "bad.coils.toml"
    p.write_text(text.replace('{ channel = "rx4", placement = "c22" }', '{ channel = "rx5", placement = "c99" }'))
    _, problems = coils.read_coils(p, strict=False)
    assert any("part round is not in /parts" in e for e in problems)
    assert any("channel rx5 is not in /rx/channels" in e for e in problems)
    assert any("placement c99 is not in /placements" in e for e in problems)


def test_schema_violation(tmp_path):
    p = tmp_path / "bad.coils.toml"
    p.write_text((ROOT / "examples" / "array4.coils.toml").read_text().replace('type = "coil"', 'type = "spiral"'))
    _, problems = coils.read_coils(p, strict=False)
    assert any('"spiral" is not one of' in e for e in problems)


def test_circle_on_axis():
    R, N, z = 0.05, 5.0, np.array([0.0, 0.02, -0.07])
    pose = {"position_m": [0, 0, 0], "axis": [0, 0, 1.0], "x": [1.0, 0, 0]}
    t = system({"loop": {"type": "circle", "diameter_m": 2 * R, "turns": N},
                "pack": {"type": "coil", "outline": {"shape": "circle", "diameter_m": 2 * R},
                         "winding": {"turns": N, "width_m": 0.0, "height_m": 0.0, "layers": [1, 1]}}},
               [dict(name="a", part="loop", **pose), dict(name="b", part="pack", **pose)])
    B = coils.field(t, np.column_stack([0 * z, 0 * z, z]))
    expected = MU0 * N * R**2 / (2 * (R**2 + z**2) ** 1.5)
    assert np.allclose(B[0, :, 2], expected, rtol=1e-10) and np.allclose(B[1], B[0], rtol=1e-12)


def test_saddle_against_magneticfieldconfigurator():
    # MagneticFieldConfigurator c1b9cc7, RectangularCoil("s", CoordinateSystem(), 1.0, 30, 0.12, 0.25, 0, 0, 0, 0.15;
    # analyticWireSegments = true) in its own frame (coil axis x, side a along z); the second point is on the arc axis
    part = {"type": "coil", "outline": {"shape": "rectangle", "size_m": [0.12, 0.25], "cornerRadius_m": 0.0},
            "winding": {"turns": 30.0, "width_m": 0.0, "height_m": 0.0, "layers": [1, 1]}, "bendRadius_m": 0.15}
    t = system({"s": part}, [dict(name="s", part="s", position_m=[0, 0, 0], axis=[1.0, 0, 0], x=[0, 0, 1.0])])
    pts = [[0.0, 0, 0], [-0.15, 0, 0], [-0.05, 0.03, 0.02], [0.06, 0.12, -0.1]]
    ref = [[2.1243516511631927e-4, 0, 0], [4.094984340697085e-5, 0, 0],
           [1.636697762174188e-4, 1.9772494641562837e-5, -5.1903685641006957e-5],
           [2.0172470793045157e-6, 9.252342569918908e-6, -2.062086620909398e-5]]
    B = coils.field(t, pts, ppr=1024)[0]
    assert np.abs(B - ref).max() < 1e-6 * np.abs(ref).max()


def test_analytic_fields():
    G = np.array([[1.0, 0, 0], [0, 1.0, 0], [0, 0, -2.0]])
    t = system({"u": {"type": "uniformField", "field_TperA": np.array([0, 0, 1e-3])},
                "g": {"type": "gradientField", "gradient_TperAm": G.T}},
               [dict(name="u", part="u", position_m=[0, 0, 0], axis=[1.0, 0, 0], x=[0, 1.0, 0]),
                dict(name="g", part="g", position_m=[0, 0, 0.1], axis=[0, 0, 1.0], x=[1.0, 0, 0])])
    B = coils.field(t, [[0.1, 0.2, 0.3]])
    assert np.allclose(B[0, 0], [1e-3, 0, 0])                 # part z is global x
    assert np.allclose(B[1, 0], G @ [0.1, 0.2, 0.2])
