import shutil
import uuid
from datetime import datetime
from pathlib import Path

import h5py
import numpy as np
import pytest

import mmrdataformat as mdf

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "torsion-array4.mmr"
SCHEMA = ROOT / "schema" / "mmr-measurement-0.3.toml"


def test_example_valid():
    assert mdf.validate(EXAMPLE) == []
    assert mdf.validate(EXAMPLE, mdf.load_schema(SCHEMA)) == []


def test_embedded_schema_is_published_schema():
    assert mdf.embedded_schema(EXAMPLE).text == SCHEMA.read_text(encoding="utf-8")


def test_decoded_values():
    f = mdf.read(EXAMPLE)
    assert f.format == "mmr-measurement" and f.version[:2] == (0, 3)
    assert isinstance(mdf.get(f.tree, "/measurement/id"), uuid.UUID)
    assert isinstance(mdf.get(f.tree, "/measurement/start"), datetime)
    assert mdf.get(f.tree, "/setup/@id") == "array4"
    data = mdf.get(f.tree, "/rx/data/f")                 # [S, C, F] in the specification
    frames = mdf.get(f.tree, "/rx/frames")
    assert data.shape[0] == len(frames["frame"]) and data.shape[1] == len(mdf.get(f.tree, "/setup/rxChannels/id"))
    assert isinstance(mdf.get(f.tree, "/setup/fieldSystems/plain"), dict)   # toml decoded


@pytest.fixture
def copy(tmp_path):
    p = tmp_path / "broken.mmr"
    shutil.copy(EXAMPLE, p)
    return p


def problems(p):
    return mdf.validate(p)


def test_missing_required(copy):
    with h5py.File(copy, "r+") as f:
        del f["rx/samplingFrequency_Hz"]
    assert any("samplingFrequency_Hz: required, missing" in e for e in problems(copy))


def test_table_rows_differ(copy):
    with h5py.File(copy, "r+") as f:
        s = f["rx/frames/start_s"][()]
        del f["rx/frames/start_s"]
        f["rx/frames/start_s"] = s[:-1]
    assert any("rows, the table has" in e for e in problems(copy))


def test_enumeration(copy):
    with h5py.File(copy, "r+") as f:
        rx = f["sequence/frameTypes/f/segments/rx"]
        v = rx[()].astype(object)
        v[0] = "sometimes"
        del f["sequence/frameTypes/f/segments/rx"]
        f.create_dataset("sequence/frameTypes/f/segments/rx", data=v, dtype=h5py.string_dtype())
    assert any('"sometimes" is not one of' in e for e in problems(copy))


def test_dimensions_disagree(copy):
    with h5py.File(copy, "r+") as f:
        f["rx/dataScale_V"] = np.ones(3)                  # C is 4 in /rx/data
    assert any("dimension C" in e for e in problems(copy))


def test_wrong_rank(copy):
    with h5py.File(copy, "r+") as f:
        d = f["rx/data/f"][()]
        del f["rx/data/f"]
        f["rx/data/f"] = d[0]
    assert any("expected 3 dimensions, found 2" in e for e in problems(copy))


def test_wrong_format(copy):
    with h5py.File(copy, "r+") as f:
        f.attrs["format"] = "something-else"
    assert any('format "something-else"' in e for e in problems(copy))


def test_unknown_nodes_kept(copy):
    with h5py.File(copy, "r+") as f:
        f["extra/value"] = np.arange(3)
    r = mdf.read(copy)
    assert "/extra" in r.unknown and r.problems == []


def test_table_rows_bind_dimension(copy):
    with h5py.File(copy, "r+") as f:
        ids = f["setup/rxChannels/id"][()]
        del f["setup/rxChannels/id"]
        f.create_dataset("setup/rxChannels/id", data=ids[:3], dtype=h5py.string_dtype())
    assert any("dimension C is" in e for e in problems(copy))
