# MMR Data Format

A file format for measurements with magneto-mechanical resonators (MMRs) and related wireless magnetic sensors:
receive data, what the transmitter was commanded to send, the setup and field systems, the sensors and what is
known about them, and the results of processing them.

**Status: draft (format version 0.3).** The format may still change before the first data release; files with a
DOI will name the format version they follow.

## Contents

| Path | What |
|---|---|
| `spec/` | The specification: chapters explaining the format ([spec/README.md](spec/README.md)) |
| `docs/` | The website, https://openmmr.github.io/MMRDataFormat/ (VitePress; built from `spec/` and `schema/` with the specification PDF by `.github/workflows/docs.yml`; local preview: `cd docs && npm install && npm run dev`) |
| `schema/` | The format, machine-readable: one schema per file type and version in the schema language `mmr-schema/1` ([schema/README.md](schema/README.md)), and the readable form generated from it |
| `examples/` | Small example files ([examples/README.md](examples/README.md)) |
| `python/` | `mmr-data-format` (import `mmrdataformat`): reader and validator, needs only h5py and NumPy |
| `julia/` | `MMRDataFormat.jl`: reader and validator, needs only HDF5.jl |

Both packages carry copies of the schemas in `schema/` (`schemaPath` in Julia, `bundled_schema` in Python);
their tests check that the copies are identical.

| File type | Schema | Extension |
|---|---|---|
| Measurement | [mmr-measurement-0.3](schema/mmr-measurement-0.3.md) | `.mmr` |
| Processings of a measurement | [mmr-processing-0.3](schema/mmr-processing-0.3.md) | `.processings.h5`, next to the measurement |
| Coil system (draft; also the field systems inside measurements) | [mmr-coils-0.1](schema/mmr-coils-0.1.md) | `.coils.toml` or HDF5 |

The design of a sensor follows a **sensor profile**, a schema of its own mounted at
`/scene/sensors/{sensor}/design`: [mmr-profile-mmr-0.1](schema/mmr-profile-mmr-0.1.md) for magneto-mechanical
resonators (torsional and cantilever), [mmr-profile-lc-0.1](schema/mmr-profile-lc-0.1.md) for resonant circuits
(LC, and LCQ with a quartz or piezo), [mmr-profile-magnetoelastic-0.1](schema/mmr-profile-magnetoelastic-0.1.md)
for magnetostrictive strips.

Every file is HDF5 and embeds the schema it was written with (dataset `/schema`), so it can be checked and
documented without the program that wrote it.

## Python

```sh
pip install "git+https://github.com/OpenMMR/MMRDataFormat#subdirectory=python"
mmrdataformat validate run1.mmr
mmrdataformat tree run1.mmr
```

```python
import mmrdataformat as mdf

f = mdf.read("run1.mmr")                       # checked against the embedded schema
data = mdf.get(f.tree, "/rx/data/f")           # NumPy order: [S, C, F] in the specification is (F, C, S)
fs = mdf.get(f.tree, "/rx/samplingFrequency_Hz")

tree, _ = mdf.coils.read_coils("setup.coils.toml")
B = mdf.coils.field(tree, [[0, 0, 0.03]])      # per placement at 1 A, with magpylib (pip install "mmr-data-format[fields]")
```

## Julia

```julia
using Pkg; Pkg.add(url = "https://github.com/OpenMMR/MMRDataFormat", subdir = "julia")
using MMRDataFormat

r = readFile("run1.mmr")                      # checked against the embedded schema
data = getpath(r.tree, "/rx/data/f")          # [S, C, F] as in the specification
validate("run1.mmr")                          # problems, empty if valid
```

MMRDataFormat reads into plain values. MMRBase (part of MMR.jl) reads and writes the format into its data model;
it takes the schemas from MMRDataFormat.jl.

## Versions

Format versions are independent of package versions; see [CHANGELOG.md](CHANGELOG.md). Before 1.0, 0.3.x only
adds optional nodes with defaults (a reader of 0.3 reads every 0.3.x file); 0.4 may restructure, with a migration.

## Licence

Code (`python/`, `julia/`) under the MIT licence ([LICENSE](LICENSE)). Specification, schemas and example files under
CC BY 4.0 ([LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md)).
