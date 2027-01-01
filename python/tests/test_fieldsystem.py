from pathlib import Path

import numpy as np
import pytest

import mmrdataformat as mdf
from mmrdataformat import fieldsystem

ROOT = Path(__file__).resolve().parents[2]
MU0 = 4e-7 * np.pi


def system(parts, placements):
    """A field-system tree as read_fieldsystem returns it (columns as arrays)."""
    cols = {k: np.array([p[k] for p in placements]) for k in placements[0]}
    return {"parts": parts, "placements": cols}


def test_examples_valid():
    files = sorted((ROOT / "examples").glob("*-fieldsystem.mmr"))
    assert len(files) >= 2
    for f in files:
        tree, problems = fieldsystem.read_fieldsystem(f, strict=False)
        assert problems == [], f


def test_bundled_schemas_are_published_schemas():
    published = sorted(p.name for p in (ROOT / "schema").glob("*.toml"))
    assert published == sorted(p.name for p in (ROOT / "python" / "src" / "mmrdataformat" / "schemas").glob("*.toml"))
    for name in published:
        format, version = name[:-5].rsplit("-", 1)
        assert mdf.bundled_schema(format, version).text == (ROOT / "schema" / name).read_text(encoding="utf-8")


def test_measured_value_in_one_row():
    tree, _ = fieldsystem.read_fieldsystem(ROOT / "examples" / "saddle-fieldsystem.mmr")
    r = tree["placements"]["resistance_Ohm"]
    assert r[0] == 1.62 and np.isnan(r[1:]).all()


def test_references():
    tree, _ = fieldsystem.read_fieldsystem(ROOT / "examples" / "array4-fieldsystem.mmr")
    tree["placements"]["part"][3] = "round"
    tree["rx"]["wiring"]["channel"][3] = "rx5"
    tree["rx"]["wiring"]["placement"][3] = "c99"
    problems = fieldsystem._references(tree)
    assert any("part round is not in /parts" in e for e in problems)
    assert any("channel rx5 is not in /rx/channels" in e for e in problems)
    assert any("placement c99 is not in /placements" in e for e in problems)


def test_schema_violation():
    tree, _ = fieldsystem.read_fieldsystem(ROOT / "examples" / "array4-fieldsystem.mmr")
    tree["parts"]["square"]["type"] = "spiral"
    _, problems, _ = mdf.check_tree(fieldsystem.schema(), tree)
    assert any('"spiral" is not one of' in e for e in problems)


def test_circle_on_axis():
    R, N, z = 0.05, 5.0, np.array([0.0, 0.02, -0.07])
    pose = {"position_m": [0, 0, 0], "axis": [0, 0, 1.0], "x": [1.0, 0, 0]}
    t = system({"loop": {"type": "circle", "diameter_m": 2 * R, "turns": N},
                "pack": {"type": "coil", "outline": {"shape": "circle", "diameter_m": 2 * R},
                         "winding": {"turns": N, "width_m": 0.0, "height_m": 0.0, "layers": [1, 1]}}},
               [dict(name="a", part="loop", **pose), dict(name="b", part="pack", **pose)])
    B = fieldsystem.field(t, np.column_stack([0 * z, 0 * z, z]))
    expected = MU0 * N * R**2 / (2 * (R**2 + z**2) ** 1.5)
    assert np.allclose(B[0, :, 2], expected, rtol=1e-10) and np.allclose(B[1], B[0], rtol=1e-12)


def test_saddle_against_reference():
    # Reference values from an independent Biot-Savart code with analytic wire segments: a 0.12 m x 0.25 m
    # rectangle of 30 turns bent on a 0.15 m radius, in its own frame (coil axis x, side a along z); the second
    # point is on the arc axis
    part = {"type": "coil", "outline": {"shape": "rectangle", "size_m": [0.12, 0.25], "cornerRadius_m": 0.0},
            "winding": {"turns": 30.0, "width_m": 0.0, "height_m": 0.0, "layers": [1, 1]}, "bendRadius_m": 0.15}
    t = system({"s": part}, [dict(name="s", part="s", position_m=[0, 0, 0], axis=[1.0, 0, 0], x=[0, 0, 1.0])])
    pts = [[0.0, 0, 0], [-0.15, 0, 0], [-0.05, 0.03, 0.02], [0.06, 0.12, -0.1]]
    ref = [[2.1243516511631927e-4, 0, 0], [4.094984340697085e-5, 0, 0],
           [1.636697762174188e-4, 1.9772494641562837e-5, -5.1903685641006957e-5],
           [2.0172470793045157e-6, 9.252342569918908e-6, -2.062086620909398e-5]]
    B = fieldsystem.field(t, pts, ppr=1024)[0]
    assert np.abs(B - ref).max() < 1e-6 * np.abs(ref).max()


def test_analytic_fields():
    G = np.array([[1.0, 0, 0], [0, 1.0, 0], [0, 0, -2.0]])
    t = system({"u": {"type": "uniformField", "field_TperA": np.array([0, 0, 1e-3])},
                "g": {"type": "gradientField", "gradient_TperAm": G.T}},
               [dict(name="u", part="u", position_m=[0, 0, 0], axis=[1.0, 0, 0], x=[0, 1.0, 0]),
                dict(name="g", part="g", position_m=[0, 0, 0.1], axis=[0, 0, 1.0], x=[1.0, 0, 0])])
    B = fieldsystem.field(t, [[0.1, 0.2, 0.3]])
    assert np.allclose(B[0, 0], [1e-3, 0, 0])                 # part z is global x
    assert np.allclose(B[1, 0], G @ [0.1, 0.2, 0.2])


def test_inner_corner_radius_against_reference():
    # Reference values from MagneticFieldConfigurator.jl (analytic wire segments): a flat 0.1 m square spiral of
    # 40 turns in 40 layers over a 0.02 m band, corner radius 0.017 m outside and 0.006 m inside
    part = {"type": "coil",
            "outline": {"shape": "rectangle", "size_m": [0.1, 0.1], "cornerRadius_m": 0.017, "innerCornerRadius_m": 0.006},
            "winding": {"turns": 40.0, "width_m": 0.02, "height_m": 0.0, "layers": [40, 1]}}
    t = system({"c": part}, [dict(name="c", part="c", position_m=[0, 0, 0], axis=[0, 0, 1.0], x=[1.0, 0, 0])])
    pts = [[0.0, 0, 0.01], [0.03, -0.02, 0.02], [0.045, 0.045, 0.005], [-0.06, 0.01, 0.04]]
    ref = [[0.0, 0.0, 0.0005339162937304874],
           [0.00023387988182981863, -0.00011173271330622614, 0.00032775411559717797],
           [0.0002604145951596737, 0.0002604145951596737, -0.00021027248105596677],
           [-9.353780638509032e-5, 1.228540640776283e-5, 2.570572408750635e-5]]
    B = fieldsystem.field(t, pts, ppr=1024)[0]
    assert np.abs(B - ref).max() < 1e-5 * np.abs(ref).max()
    plain = fieldsystem.field(system({"c": {**part, "outline": {k: v for k, v in part["outline"].items() if k != "innerCornerRadius_m"}}},
                               [dict(name="c", part="c", position_m=[0, 0, 0], axis=[0, 0, 1.0], x=[1.0, 0, 0])]), pts, ppr=1024)[0]
    assert abs(plain[0, 2] - B[0, 2]) > 1e-3 * abs(B[0, 2])   # the inner radius matters


def test_magnetometers():
    tree, problems = fieldsystem.read_fieldsystem(ROOT / "examples" / "magnetometer-fieldsystem.mmr")
    names = list(tree["placements"]["name"])
    k = {n: i for i, n in enumerate(names)}
    B = np.tile([3e-6, -2e-6, 6e-6], (len(names), 1))
    u = fieldsystem.magnetometer_output(tree, B)
    assert np.isnan(u[k["loop"]])
    # the sensitivity measured on fg1x takes precedence over the part's; each axis sees its component
    np.testing.assert_allclose(u[[k["fg1x"], k["fg1y"], k["fg1z"]]], [1.02e5 * 3e-6, 1e5 * -2e-6, 1e5 * 6e-6])
    np.testing.assert_allclose(u[k["opm1"]], 1e6 * 7e-6)                            # the magnitude
    # a homogeneous field cancels in the gradiometer channel
    w = tree["rx"]["wiring"]
    ug = sum(f * u[k[p]] for c, p, f in zip(w["channel"], w["placement"], w["factor"]) if c == "gradX")
    assert abs(ug) < 1e-12
    # the magnetometers generate no field
    F = fieldsystem.field(tree, [[0, 0, 0.03]])
    assert np.any(F[k["loop"]] != 0) and np.all(F[k["fg1x"]] == 0)
    assert fieldsystem.magnetometer_output(tree, np.zeros((len(names), 4, 3))).shape == (len(names), 4)


def test_magnetometer_references():
    tree, _ = fieldsystem.read_fieldsystem(ROOT / "examples" / "magnetometer-fieldsystem.mmr")
    tree["tx"]["wiring"] = {"channel": ["drive"], "placement": ["fg1x"]}
    del tree["parts"]["opm"]["magnetometer"]
    problems = fieldsystem._references(tree)
    assert any("fg1x is a magnetometer and cannot transmit" in e for e in problems)
    assert any("/parts/opm: a magnetometer needs" in e for e in problems)
