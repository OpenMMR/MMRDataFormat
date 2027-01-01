# Schema language `mmr-schema/1`

A schema is a TOML file that lists the HDF5 nodes of one file type in one version. It is the single source for
reading, writing, validating and documenting files; every file embeds the text of its schema as the dataset
`/schema`, and carries the root attributes `format` and `version`.

## Header

```toml
schema = "mmr-schema/1"          # the language
format = "mmr-measurement"       # the file type
version = "0.3"                  # format version (0.3 = 0.3.0)
title = "MMR measurement file"
doc = """…"""                    # purpose and conventions of the format
```

## Dimensions

Named dimensions tie the shapes of several nodes together: every node with dimension `C` must have the same
length there.

```toml
[dimensions]
C = "RX channels"                                                     # global
S = { doc = "stored samples per frame", scope = "/rx/data/{frameType}" }   # bound per instance of the scope
```

A dimension with a `scope` is bound separately for every concrete path that the scope matches: `S` may differ
between `/rx/data/a` and `/rx/data/b`, but must agree within one of them.

## Nodes

Each `[[node]]` describes one HDF5 object. Keys:

| Key | Meaning | Default |
|---|---|---|
| `path` | Path from the root. `{name}` matches one path segment (a group per element of a list, named by its id); `@name` is an attribute | required |
| `kind` | `group`, `dataset`, `attribute` or `table` | `attribute` if the path has `@`, else `dataset` |
| `dtype` | Element type (below); a list of number types allows each of them, the first is used when writing | `float64`; `string` with `enum` |
| `enum` | Allowed values of a string | none |
| `open` | `true`: values outside `enum` are allowed (the enumeration may grow in a patch version) | `false` |
| `shape` | Dimensions in Julia (column-major) order, first index fastest: names from `[dimensions]` or fixed sizes | scalar |
| `unit` | SI unit, for documentation (names of quantities also carry the unit, e.g. `f_Hz`) | none |
| `required` | Whether the node must be present | `true` unless a `default` is given |
| `default` | Value of an absent optional node | none |
| `since` | Format version that added the node; a reader does not require it in older files | the first version of the series |
| `doc` | Description | |
| `chunk`, `deflate` | HDF5 storage hints for writers (one chunk entry per dimension; `"1"` or a dimension name) | none |
| `rows` | For `kind = "table"`: a dimension that the number of rows binds (the rows of `/setup/rxChannels` are the `C` of `/rx/data`) | none |
| `profile` | For `kind = "group"`: `true` makes the group a profile mount point (see below) | `false` |
| `embed` | For `kind = "group"`: `"<format>-<major.minor>"` makes the group a mount point for that schema (see below) | none |
| `column` | For `kind = "table"`: the columns, each with `name` and the keys `dtype`, `enum`, `open`, `shape`, `unit`, `required`, `default`, `since`, `doc` | |

**Shapes and NumPy.** Shapes are given in Julia order. C, NumPy and h5py see them reversed: a dataset of shape
`["S", "C", "F"]` is read by h5py as an array of shape `(F, C, S)`.

**Tables.** A table is a group with one dataset per column, all with the same number of rows. The rows are an
extra last dimension of every column (in Julia order; the first axis in NumPy). Optional columns with a default
are filled for every row when absent.

**Profiles.** Some content depends on the kind of thing described: the design of an MMR has magnets and
mode shapes, that of an LC sensor a coil and a capacitance. A group with `profile = true` is a mount point for
such content. The schema itself declares only some nodes below it, at least the attributes `@profile` and
`@profileVersion`; these name a **profile schema**, an ordinary schema file with `format =
"mmr-profile-<name>"` whose paths are relative to the mount point (`/bodies` in the profile is
`<mount>/bodies` in the file). Its dimensions are its own. A reader checks the content against the embedded
(or a known) profile schema; for a profile it does not know, it keeps the content unchecked and reports the
mount point as unknown.

**Embedded formats.** A group with `embed = "<format>-<major.minor>"` mounts a fixed schema the same way: the
field systems of a measurement are field systems, `embed = "mmr-fieldsystem-0.1"`, so a field system reads the same
inside a measurement as on its own. Every file carries the text of each schema it mounts (profiles and embedded
formats) as `/subschemas/<format>-<version>` (next to `/schema`), so it stays self-describing.

**Variants.** Where a node comes in variants (a waveform is `off`, `tones`, `chirp` or `samples`), an attribute
`kind` with a closed enumeration names the variant, and the schema lists the nodes of every variant as optional.

## Element types

| `dtype` | Stored as |
|---|---|
| `float32`, `float64`, `int16`, `int32`, `int64`, `uint8` | the HDF5 number type |
| `bool` | `uint8` (0 or 1) |
| `string` | variable-length UTF-8 string |
| `uuid` | string, canonical form `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` |
| `datetime` | string, ISO 8601 without time zone (`2026-12-14T07:31:58.958`) |
| `toml` | string holding a TOML document: free-form values (settings, payloads, field systems) |

## Rules a valid file follows

1. The root attributes `format` and `version` name the schema's format and a version of the same major and minor
   number (a 0.3 schema reads 0.3.x files).
2. Every required node is present for every instance of its parent (nodes added after the file's version are
   not required).
3. Values have the element type of their node; strings of a closed enumeration are among its values.
4. Arrays have the number of dimensions of their shape, fixed sizes match, and every named dimension has one
   length within its scope.
5. The columns of a table have one number of rows.
6. Nodes the schema does not know are allowed; readers keep them (they may come from a newer patch version).
7. The content of a mount point follows the schema it mounts (the profile its attributes name, or the embedded
   format), by the same rules.

## Versions

- 0.3.x (patch) adds only optional nodes or columns, each with `since` and a default, and values of open
  enumerations.
- A new minor version before 1.0 (0.4) may rename and restructure; readers migrate older files.
- From 1.0 on, minor versions are additive and major versions breaking.

## Readable form

`<format>-<version>.md` is generated from the schema by `schemaMarkdown` of MMRDataFormat.jl; its tests check
that the file is up to date. After changing a schema:

```sh
julia --project=julia -e 'using MMRDataFormat; for f in filter(endswith(".toml"), readdir("schema"; join = true))
  write(replace(f, ".toml" => ".md"), schemaMarkdown(loadSchema(f))); cp(f, joinpath("julia/schemas", basename(f)); force = true)
  cp(f, joinpath("python/src/mmrdataformat/schemas", basename(f)); force = true); end'
```
