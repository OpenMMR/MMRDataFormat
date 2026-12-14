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


def profiles(name, ver):
    return PROFILE if (name, ver) == ("spring", "0.1") else None


def thing(design):
    return {"things": {"a": {"design": design}}}


GOOD = {"@profile": "spring", "@profileVersion": "0.1", "stiffness_Npm": np.float64(2.5),
        "coefficients": np.array([1.0, 2.0])}


def test_profile_checked_and_defaults():
    used = set()
    t, errs, unknown = mdf.check_tree(CORE, thing(dict(GOOD)), decode_values=True, profiles=profiles, used=used)
    assert errs == [] and unknown == [] and used == {("spring", "0.1")}
    assert t["things"]["a"]["design"]["linear"] is True


def test_profile_errors_have_full_paths():
    _, errs, _ = mdf.check_tree(CORE, thing({**GOOD, "stiffness_Npm": "stiff"}), profiles=profiles)
    assert any(e.startswith("/things/a/design/stiffness_Npm: expected numbers") for e in errs)
    bad = dict(GOOD)
    del bad["coefficients"]
    _, errs, _ = mdf.check_tree(CORE, thing(bad), profiles=profiles)
    assert "/things/a/design/coefficients: required, missing" in errs


def test_unknown_profile_kept():
    t, errs, unknown = mdf.check_tree(CORE, thing({**GOOD, "@profile": "other"}), profiles=profiles)
    assert errs == [] and unknown == ["/things/a/design (profile other 0.1)"]
    assert t["things"]["a"]["design"]["stiffness_Npm"] == 2.5


def test_only_groups_mount():
    with pytest.raises(mdf.SchemaError):
        mdf.parse_schema(CORE.text.replace('path = "/things/{thing}/design@profile"\ndtype = "string"',
                                           'path = "/things/{thing}/design@profile"\ndtype = "string"\nprofile = true'))
