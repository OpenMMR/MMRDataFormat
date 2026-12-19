import numpy as np
import pytest

import mmrdataformat as mdf

CORE = mdf.parse_schema('''
schema = "mmr-schema/1"
format = "test-core"
version = "0.3"
[[node]]
path = "/things"
kind = "group"
[[node]]
path = "/things/{thing}"
kind = "group"
[[node]]
path = "/things/{thing}/design"
kind = "group"
profile = true
[[node]]
path = "/things/{thing}/design@profile"
dtype = "string"
[[node]]
path = "/things/{thing}/design@profileVersion"
dtype = "string"
''')
PROFILE = mdf.parse_schema('''
schema = "mmr-schema/1"
format = "mmr-profile-spring"
version = "0.1"
[dimensions]
N = "coefficients"
[[node]]
path = "/stiffness_Npm"
[[node]]
path = "/coefficients"
shape = ["N"]
[[node]]
path = "/linear"
dtype = "bool"
default = true
''')


def schemas(format, ver):
    return PROFILE if (format, ver) == ("mmr-profile-spring", "0.1") else None


def thing(design):
    return {"things": {"a": {"design": design}}}


GOOD = {"@profile": "spring", "@profileVersion": "0.1", "stiffness_Npm": np.float64(2.5),
        "coefficients": np.array([1.0, 2.0])}


def test_profile_checked_and_defaults():
    used = set()
    t, errs, unknown = mdf.check_tree(CORE, thing(dict(GOOD)), decode_values=True, schemas=schemas, used=used)
    assert errs == [] and unknown == [] and used == {("mmr-profile-spring", "0.1")}
    assert t["things"]["a"]["design"]["linear"] is True


def test_profile_errors_have_full_paths():
    _, errs, _ = mdf.check_tree(CORE, thing({**GOOD, "stiffness_Npm": "stiff"}), schemas=schemas)
    assert any(e.startswith("/things/a/design/stiffness_Npm: expected numbers") for e in errs)
    bad = dict(GOOD)
    del bad["coefficients"]
    _, errs, _ = mdf.check_tree(CORE, thing(bad), schemas=schemas)
    assert "/things/a/design/coefficients: required, missing" in errs


def test_unknown_profile_kept():
    t, errs, unknown = mdf.check_tree(CORE, thing({**GOOD, "@profile": "other"}), schemas=schemas)
    assert errs == [] and unknown == ["/things/a/design (mmr-profile-other 0.1)"]
    assert t["things"]["a"]["design"]["stiffness_Npm"] == 2.5


def test_only_groups_mount():
    with pytest.raises(mdf.SchemaError):
        mdf.parse_schema(CORE.text.replace('path = "/things/{thing}/design@profile"\ndtype = "string"',
                                           'path = "/things/{thing}/design@profile"\ndtype = "string"\nprofile = true'))


EMBED = mdf.parse_schema('''
schema = "mmr-schema/1"
format = "test-core"
version = "0.3"
[[node]]
path = "/systems"
kind = "group"
[[node]]
path = "/systems/{system}"
kind = "group"
embed = "mmr-coils-0.1"
''')


def test_embedded_format_checked():
    from pathlib import Path
    from mmrdataformat import coils
    tree, problems = coils.read_coils(Path(__file__).parents[2] / "examples" / "array4.coils.toml")
    assert problems == []
    used = set()
    _, errs, unknown = mdf.check_tree(EMBED, {"systems": {"a": tree}}, used=used)
    assert errs == [] and unknown == [] and used == {("mmr-coils", "0.1")}
    bad = dict(tree)
    del bad["placements"]
    _, errs, _ = mdf.check_tree(EMBED, {"systems": {"a": bad}})
    assert "/systems/a/placements: required, missing" in errs
    with pytest.raises(mdf.SchemaError):
        mdf.parse_schema(EMBED.text.replace('embed = "mmr-coils-0.1"', 'embed = "mmr-coils"'))


SENSORS = mdf.parse_schema('''
schema = "mmr-schema/1"
format = "test-core"
version = "0.3"
[[node]]
path = "/sensors"
kind = "group"
[[node]]
path = "/sensors/{sensor}"
kind = "group"
[[node]]
path = "/sensors/{sensor}/design"
kind = "group"
profile = true
[[node]]
path = "/sensors/{sensor}/design@profile"
dtype = "string"
[[node]]
path = "/sensors/{sensor}/design@profileVersion"
dtype = "string"
[[node]]
path = "/sensors/{sensor}/design@id"
dtype = "string"
[[node]]
path = "/sensors/{sensor}/design@name"
dtype = "string"
[[node]]
path = "/sensors/{sensor}/design@version"
dtype = "string"
''')


def _design(name):
    import tomllib
    from pathlib import Path
    with open(Path(__file__).parents[2] / "examples" / name, "rb") as f:
        return _arrays(tomllib.load(f))


# Lists as NumPy arrays, as they come from HDF5.
def _arrays(x):
    if isinstance(x, dict):
        return {k: _arrays(v) for k, v in x.items()}
    return np.array(x) if isinstance(x, list) else x


@pytest.mark.parametrize("name", ["lc-quartz.design.toml", "magnetoelastic-strip.design.toml"])
def test_profile_examples_valid(name):
    d = _design(name)
    used = set()
    _, errs, unknown = mdf.check_tree(SENSORS, {"sensors": {"a": {"design": d}}}, decode_values=True, schemas=mdf.find_bundled, used=used)
    assert errs == [] and unknown == [] and used == {("mmr-profile-" + d["@profile"], d["@profileVersion"])}


def test_profile_examples_checked():
    d = _design("magnetoelastic-strip.design.toml")
    del d["strips"]["s1"]["material"]["youngsModulus_Pa"]
    _, errs, _ = mdf.check_tree(SENSORS, {"sensors": {"a": {"design": d}}}, schemas=mdf.find_bundled)
    assert "/sensors/a/design/strips/s1/material/youngsModulus_Pa: required, missing" in errs
