"""Reading files of the MMR Data Format with h5py."""
from dataclasses import dataclass

import h5py
import numpy as np

from .schema import Schema, _text, _version, check_tree, find_bundled, parse_schema


class FormatError(ValueError):
    """A file that does not match its schema."""


@dataclass
class File:
    """A file read and checked against a schema.

    tree: the content as nested dicts (attributes under "@name", tables as dicts of columns), values decoded
    (strings as str, uuid, datetime, toml as dicts). Arrays have NumPy (C) order: a dataset of shape [S, C, F]
    in the specification is an array of shape (F, C, S).
    """
    format: str
    version: tuple
    schema: Schema
    tree: dict
    unknown: list
    problems: list


def raw_tree(g):
    """Everything below an HDF5 group as nested dicts, values as h5py returns them."""
    d = {"@" + k: v for k, v in g.attrs.items()}
    for k, obj in g.items():
        d[k] = raw_tree(obj) if isinstance(obj, h5py.Group) else obj[()]
    return d


def embedded_schema(path):
    """The schema a file carries in its dataset /schema."""
    with h5py.File(path, "r") as f:
        text = f["schema"][()]
    return parse_schema(text.decode("utf-8") if isinstance(text, bytes) else text)


def read(path, schema=None, strict=True):
    """Read a file and check it against `schema` (default: the schema embedded in the file).

    The file's format must be the schema's, and its version must have the same major and minor number
    (0.3.x for a schema 0.3.y). Missing optional nodes get their default. The content of mount points (profiles,
    embedded formats) is checked against the schemas the file carries (/subschemas) or bundled with this package. With strict, problems raise a
    FormatError; otherwise they are returned in File.problems.
    """
    schema = schema or embedded_schema(path)
    with h5py.File(path, "r") as f:
        fmt = f.attrs.get("format", "")
        if fmt != schema.format:
            raise FormatError(f'{path}: format "{fmt}", expected "{schema.format}"')
        version = _version(f.attrs["version"])
        if version[:2] != schema.version[:2]:
            raise FormatError(f"{path}: version {'.'.join(map(str, version))} cannot be read with the schema "
                              f"{'.'.join(map(str, schema.version))} (other major or minor)")
        raw = raw_tree(f)
    embedded = {k: parse_schema(_text(t)) for k, t in raw.pop("subschemas", {}).items()}
    for k in ("@format", "@version", "schema"):
        raw.pop(k, None)

    def schemas(format, ver):
        return embedded.get(f"{format}-{ver}") or find_bundled(format, ver)

    tree, problems, unknown = check_tree(schema, raw, version=version, decode_values=True, schemas=schemas)
    if strict and problems:
        raise FormatError(f"{path}: " + "; ".join(problems))
    return File(schema.format, version, schema, tree, unknown, problems)


def validate(path, schema=None):
    """Problems of a file against `schema` (default: its embedded schema); empty if it is valid."""
    try:
        return read(path, schema, strict=False).problems
    except FormatError as e:
        return [str(e)]


def get(tree, path):
    """The value at a path such as "/rx/data/f" or "/setup/@id"."""
    node = tree
    head, _, attr = path.partition("@")
    for seg in [s for s in head.split("/") if s]:
        node = node[seg]
    return node["@" + attr] if attr else node
