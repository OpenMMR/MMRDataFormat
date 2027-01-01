"""Schemas in the language mmr-schema/1 and the check of a tree against them.

A tree is what `read` returns: a dict per HDF5 group (attributes under "@name"), the value per dataset, and a
dict of columns per table. Shapes in a schema are given in Julia (column-major) order; NumPy arrays read with
h5py have them reversed, and the check compares accordingly.

A group node can mount another schema: its content (apart from the nodes the schema itself declares below it)
is defined by that schema, whose paths are relative to the mount point. With `profile = true` the group's
attributes @profile and @profileVersion name a profile schema (format mmr-profile-<name>); with
`embed = "<format>-<major.minor>"` the schema is fixed (e.g. a field system, mmr-fieldsystem-0.1).
"""
import re
import tomllib
import uuid
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

LANGUAGE = "mmr-schema/1"
KINDS = ("group", "dataset", "attribute", "table")
NUMBERS = {"float32": np.float32, "float64": np.float64, "int16": np.int16, "int32": np.int32,
           "int64": np.int64, "uint8": np.uint8}
DTYPES = tuple(NUMBERS) + ("bool", "string", "uuid", "datetime", "toml")
NODE_KEYS = {"path", "kind", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc",
             "column", "chunk", "deflate", "rows", "profile", "embed"}
COLUMN_KEYS = {"name", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc"}


class SchemaError(ValueError):
    """A schema that does not follow mmr-schema/1."""


def _version(s):
    parts = [int(p) for p in str(s).split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


@dataclass
class Node:
    path: str
    kind: str
    dtype: str
    dtypes: list
    enum: list
    open: bool
    shape: list
    unit: str
    required: bool
    default: object
    since: tuple
    doc: str
    columns: list = field(default_factory=list)
    rows: str = ""                # dimension bound by the row count of a table
    pattern: re.Pattern = None
    profile: bool = False         # a mount point for a profile schema
    embed: str = ""               # a mount point for this schema ("<format>-<major.minor>"), or ""

    @property
    def mount(self):
        return self.profile or bool(self.embed)


@dataclass
class Schema:
    format: str
    version: tuple
    title: str
    doc: str
    dimensions: dict          # name -> (doc, scope)
    nodes: list
    text: str

    def node_for(self, path):
        for n in self.nodes:
            if n.pattern.match(path):
                return n
        return None


def parse_schema(text):
    """Parse the TOML text of a schema."""
    d = tomllib.loads(text)
    if d.get("schema") != LANGUAGE:
        raise SchemaError(f'schema: `schema = "{LANGUAGE}"` missing')
    if "format" not in d or "version" not in d:
        raise SchemaError("schema: `format` and `version` are required")
    version = _version(d["version"])
    dims = {}
    for k, v in d.get("dimensions", {}).items():
        dims[k] = (v, "/") if isinstance(v, str) else (v.get("doc", ""), v.get("scope", "/"))
    nodes = [_node(n, version, dims) for n in d.get("node", [])]
    paths = [n.path for n in nodes]
    dup = {p for p in paths if paths.count(p) > 1}
    if dup:
        raise SchemaError(f"schema: node {sorted(dup)[0]} given twice")
    return Schema(d["format"], version, d.get("title", ""), d.get("doc", ""), dims, nodes, text)


def load_schema(path):
    with open(path, encoding="utf-8") as f:
        return parse_schema(f.read())


def _node(n, version, dims, column=False):
    where = f"column {n.get('name', '?')}" if column else f"node {n.get('path', '?')}"
    extra = set(n) - (COLUMN_KEYS if column else NODE_KEYS)
    if extra:
        raise SchemaError(f"schema, {where}: unknown keys {', '.join(sorted(extra))}")
    path = n["name"] if column else n.get("path", "")
    if not column and not path.startswith("/"):
        raise SchemaError(f"schema, {where}: the path must start with /")
    kind = "dataset" if column else n.get("kind", "attribute" if "@" in path else "dataset")
    if kind not in KINDS:
        raise SchemaError(f"schema, {where}: kind must be one of {', '.join(KINDS)}")
    enum = list(n.get("enum", []))
    dts = n.get("dtype", ("" if kind in ("group", "table") else "float64") if not enum else "string")
    dtypes = list(dts) if isinstance(dts, list) else [dts]
    for t in dtypes:
        if kind not in ("group", "table") and t not in DTYPES:
            raise SchemaError(f"schema, {where}: unknown dtype {t}")
    if len(dtypes) > 1 and not all(t in NUMBERS for t in dtypes):
        raise SchemaError(f"schema, {where}: alternative element types must be numbers")
    if enum and dtypes[0] != "string":
        raise SchemaError(f"schema, {where}: an enumeration is a string")
    shape = [str(s) for s in n.get("shape", [])]
    for s in shape:
        if not s.isdigit() and s not in dims:
            raise SchemaError(f"schema, {where}: dimension {s} is not declared")
    rows = n.get("rows", "")
    if rows and not (kind == "table" and rows in dims):
        raise SchemaError(f"schema, {where}: rows names a declared dimension and is for tables only")
    required = bool(n.get("required", "default" not in n))
    if required and "default" in n:
        raise SchemaError(f"schema, {where}: a required node has no default")
    since = _version(n.get("since", f"{version[0]}.{version[1]}"))
    if since > version:
        raise SchemaError(f"schema, {where}: since is newer than the schema")
    profile = bool(n.get("profile", False))
    embed = n.get("embed", "")
    if (profile or embed) and kind != "group":
        raise SchemaError(f"schema, {where}: only a group can be a mount point")
    if profile and embed:
        raise SchemaError(f"schema, {where}: profile and embed exclude each other")
    if embed and split_schema_name(embed) is None:
        raise SchemaError(f'schema, {where}: embed is "<format>-<major.minor>"')
    columns = [_node(c, version, dims, column=True) for c in n.get("column", [])]
    if kind == "table" and not columns:
        raise SchemaError(f"schema, {where}: a table needs columns")
    return Node(path, kind, dtypes[0], dtypes, enum, bool(n.get("open", False)), shape, n.get("unit", ""), required,
                n.get("default"), since, n.get("doc", ""), columns, rows, _pattern(path), profile, embed)


def _pattern(path):
    """"/rx/data/{frameType}" -> ^/rx/data/([^/@]+)$"""
    parts = re.split(r"\{[^}]+\}", path)
    return re.compile("^" + "([^/@]+)".join(re.escape(p) for p in parts) + "$")


# ---------------------------------------------------------------- values

def _text(x):
    return x.decode("utf-8") if isinstance(x, bytes) else str(x)


def decode(node, x, path, errs):
    """Decoded value of a stored one; problems are appended to errs."""
    dt = node.dtype
    try:
        if dt in NUMBERS:
            a = np.asarray(x)
            if not (np.issubdtype(a.dtype, np.number) or a.dtype == np.bool_):
                errs.append(f"{path}: expected numbers ({dt}), found {a.dtype}")
                return x
            allowed = [np.dtype(NUMBERS[t]) for t in node.dtypes]
            t = a.dtype if a.dtype in allowed else allowed[0]
            return a.astype(t)[()] if a.ndim == 0 else a.astype(t)
        if dt == "bool":
            a = np.asarray(x)
            return bool(a) if a.ndim == 0 else a.astype(bool)
        if dt == "string":
            v = _map(_text, x)
            if node.enum and not node.open:
                for e in (v if isinstance(v, np.ndarray) else [v]):
                    if e not in node.enum:
                        errs.append(f'{path}: "{e}" is not one of {", ".join(node.enum)}')
            return v
        if dt == "uuid":
            return _map(lambda e: uuid.UUID(_text(e)), x)
        if dt == "datetime":
            return _map(lambda e: datetime.fromisoformat(_text(e)), x)
        if dt == "toml":
            if isinstance(x, dict):
                return x
            return _map(lambda e: tomllib.loads(_text(e)), x)
    except Exception as e:  # noqa: BLE001  any failure to decode is a problem of the file
        errs.append(f"{path}: cannot be read as {dt} ({str(e)[:120]})")
    return x


def _map(f, x):
    if isinstance(x, np.ndarray) and x.ndim > 0:
        out = np.empty(x.shape, dtype=object)
        for i, e in np.ndenumerate(x):
            out[i] = f(e)
        return out
    if isinstance(x, np.ndarray):
        x = x[()]
    return f(x)


def _shape_of(x):
    return np.shape(x) if isinstance(x, np.ndarray) else ()


def check_shape(schema, node, x, path, dims, errs, rows=None):
    shape = node.shape + (["__rows"] if rows is not None else [])
    s = _shape_of(x)[::-1]                          # Julia order
    if not shape:
        if s:
            errs.append(f"{path}: expected a scalar, found an array of shape {_shape_of(x)}")
        return
    if not isinstance(x, np.ndarray) or not s:
        errs.append(f"{path}: expected {len(shape)} dimensions, found a scalar")
        return
    if len(s) != len(shape):
        errs.append(f"{path}: expected {len(shape)} dimensions, found {len(s)}")
        return
    for i, (name, n) in enumerate(zip(shape, s)):
        if name == "__rows":
            if rows[0] is None:
                rows[0] = n
            elif rows[0] != n:
                errs.append(f"{path}: {n} rows, the table has {rows[0]}")
        elif name.isdigit():
            if n != int(name):
                errs.append(f"{path}: dimension {i + 1} is {n}, expected {name}")
        else:
            _bind(schema, dims, name, n, path, errs)


def _bind(schema, dims, name, n, path, errs):
    key = (_dim_scope(schema, name, path), name)
    if key in dims and dims[key] != n:
        errs.append(f"{path}: dimension {name} is {n} here, {dims[key]} elsewhere")
    dims.setdefault(key, n)


def _dim_scope(schema, name, path):
    scope = schema.dimensions[name][1]
    if scope == "/":
        return "/"
    n = scope.count("/")
    return "/".join(path.split("/")[: n + 1])


def _column_default(c, rows):
    """A column's default for every row, as NumPy arrays (rows first)."""
    d = np.asarray(c.default)
    if d.ndim == 0:
        return np.full(rows, c.default)
    dims = [int(s) if s.isdigit() else 0 for s in c.shape]
    if 0 in dims:
        return np.tile(d, (rows, 1))
    return np.tile(d.reshape(dims[::-1]), (rows,) + (1,) * len(dims))


# ---------------------------------------------------------------- trees

def check_tree(schema, tree, version=None, decode_values=False, schemas=None, used=None):
    """Check a tree against the schema. Returns (tree, problems, unknown paths).

    Element types, enumerations, shapes and dimensions, required nodes (a node newer than `version` is not
    required) and tables are checked. With decode_values, values are decoded and missing optional nodes get
    their default. Nodes the schema does not know are kept and listed.

    The content of a mount point is checked against schemas(format, version) (a Schema, or None if the schema
    is not known: then the content is kept unchecked and the mount point listed as unknown); the default looks
    for a bundled schema. The (format, version) pairs found are added to the set `used` if given.
    """
    version = schema.version if version is None else version
    errs, unknown, dims = [], [], {}
    ctx = _Ctx(errs, unknown, dims, decode_values, schemas or find_bundled, used)
    out = _walk(schema, tree, "", ctx)
    for node in schema.nodes:
        parent, last = _split(node.path)
        for ppath, pnode in _instances(out, parent):
            if not isinstance(pnode, dict) or "{" in last or last in pnode:
                continue
            if node.default is not None:
                p = _join(ppath, last)
                pnode[last] = decode(node, node.default, p, errs) if decode_values else node.default
            elif node.required and node.since <= version:
                errs.append(f"{_join(ppath, last)}: required, missing")
    return out, errs, unknown


def _split(path):
    if "@" in path:
        i = path.rindex("@")
        return path[:i], path[i:]
    i = path.rindex("/")
    return path[:i], path[i + 1:]


def _join(p, last):
    return (p or "/") + last if last.startswith("@") else p + "/" + last


def _instances(tree, template):
    res = [("", tree)]
    for seg in [s for s in template.split("/") if s]:
        nxt = []
        for p, node in res:
            if not isinstance(node, dict):
                continue
            if seg.startswith("{"):
                nxt += [(p + "/" + k, v) for k, v in node.items() if not k.startswith("@") and isinstance(v, dict)]
            elif seg in node:
                nxt.append((p + "/" + seg, node[seg]))
        res = nxt
    return res


@dataclass
class _Ctx:
    errs: list
    unknown: list
    dims: dict
    dec: bool
    schemas: object
    used: object


def _child(path, key):
    return (path or "/") + key if key.startswith("@") else path + "/" + key


def _walk(schema, node, path, ctx):
    out = {}
    for key, v in node.items():
        p = _child(path, key)
        spec = schema.node_for(p)
        if spec is None:
            ctx.unknown.append(p)
            out[key] = v
        elif spec.kind == "group":
            if not isinstance(v, dict):
                ctx.errs.append(f"{p}: expected a group")
                out[key] = v
            elif spec.mount:
                out[key] = _walk_mount(schema, spec, v, p, ctx)
            else:
                out[key] = _walk(schema, v, p, ctx)
        elif spec.kind == "table":
            out[key] = _walk_table(schema, spec, v, p, ctx.errs, ctx.dims, ctx.dec)
        else:
            if isinstance(v, dict) and spec.dtype != "toml":
                ctx.errs.append(f"{p}: expected a value, found a group")
                out[key] = v
                continue
            x = decode(spec, v, p, ctx.errs)
            check_shape(schema, spec, x, p, ctx.dims, ctx.errs)
            out[key] = x if ctx.dec else v
    return out


def profile_of(node):
    """The profile a mount point names, as (name, version), or None."""
    name, ver = node.get("@profile"), node.get("@profileVersion")
    if name is None or ver is None:
        return None
    return _text(np.asarray(name)[()]), _text(np.asarray(ver)[()])


def split_schema_name(name):
    """"mmr-fieldsystem-0.1" as ("mmr-fieldsystem", "0.1"); None if it has no version."""
    fmt, _, ver = name.rpartition("-")
    try:
        _version(ver)
    except ValueError:
        return None
    return (fmt, ver) if fmt else None


def mounted_schema(spec, node):
    """The schema mounted at a mount point with content `node`, as (format, version), or None."""
    if spec.embed:
        return split_schema_name(spec.embed)
    pr = profile_of(node)
    return ("mmr-profile-" + pr[0], pr[1]) if pr else None


def _walk_mount(schema, spec, v, path, ctx):
    outer = {k: x for k, x in v.items() if schema.node_for(_child(path, k)) is not None}
    inner = {k: x for k, x in v.items() if k not in outer}
    out = _walk(schema, outer, path, ctx)
    m = mounted_schema(spec, v)
    ms = ctx.schemas(*m) if m else None
    if ms is None:
        if inner:
            ctx.unknown.append(f"{path} ({m[0]} {m[1]})" if m else f"{path} (no profile named)")
        out.update(inner)
        return out
    if ctx.used is not None:
        ctx.used.add(m)
    sub, errs, unknown = check_tree(ms, inner, version=_version(m[1]), decode_values=ctx.dec,
                                    schemas=ctx.schemas, used=ctx.used)
    ctx.errs += [path + e for e in errs]            # paths of the mounted schema are relative to the mount point
    ctx.unknown += [path + u for u in unknown]
    out.update(sub)
    return out


def _walk_table(schema, spec, v, path, errs, dims, dec):
    if not isinstance(v, dict):
        errs.append(f"{path}: expected a table (a group of columns)")
        return v
    out, rows = {}, [None]
    for c in spec.columns:
        p = path + "/" + c.path
        if c.path not in v:
            if c.required:
                errs.append(f"{p}: required column, missing")
            continue
        x = decode(c, v[c.path], p, errs)
        if not isinstance(x, np.ndarray) or x.ndim == 0:
            errs.append(f"{p}: a column is an array")
            continue
        check_shape(schema, c, x, p, dims, errs, rows=rows)
        out[c.path] = x if dec else v[c.path]
    for k, x in v.items():
        out.setdefault(k, x)
    if spec.rows and rows[0] is not None:
        _bind(schema, dims, spec.rows, rows[0], path, errs)
    for c in spec.columns:
        if c.path not in out and c.default is not None and rows[0] is not None:
            out[c.path] = _column_default(c, rows[0])
    return out


def bundled_schema(format, version):
    """A schema bundled with this package, e.g. bundled_schema("mmr-measurement", "0.3"); the same files as in
    schema/ of the MMRDataFormat repository."""
    from importlib import resources
    text = resources.files("mmrdataformat").joinpath("schemas", f"{format}-{version}.toml").read_text(encoding="utf-8")
    return parse_schema(text)


def find_bundled(format, version):
    """The schema of that format and version (any patch version) bundled with this package, or None."""
    try:
        v = _version(version)
        s = bundled_schema(format, f"{v[0]}.{v[1]}")
    except (FileNotFoundError, ValueError):
        return None
    return s if s.format == format else None
