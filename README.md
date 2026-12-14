# MMR Data Format

A file format for measurements with magneto-mechanical resonators (MMRs) and related wireless magnetic sensors:
receive data, what the transmitter was commanded to send, the setup and field systems, the sensors and what is
known about them, and the results of processing them.

**Status: draft (format version 0.3).** The format may still change before the first data release; files with a
DOI will name the format version they follow.

## Contents

| Path | What |
|---|---|
| `schema/` | The format, machine-readable: one schema per file type and version in the schema language `mmr-schema/1` ([schema/README.md](schema/README.md)), and the readable form generated from it |
| `examples/` | Small example files ([examples/README.md](examples/README.md)) |
| `python/` | `mmrformat`: reader and validator, needs only h5py and NumPy |
| `julia/` | `MMRFormat`: reader and validator, needs only HDF5.jl |

| File type | Schema | Extension |
|---|---|---|
| Measurement | [mmr-measurement-0.3](schema/mmr-measurement-0.3.md) | `.mmr` |
| Processings of a measurement | [mmr-processing-0.3](schema/mmr-processing-0.3.md) | `.processings.h5`, next to the measurement |
| Coil system (draft, not yet embedded in measurements) | [mmr-coils-0.1](schema/mmr-coils-0.1.md) | `.coils.toml` or HDF5 |

Every file is HDF5 and embeds the schema it was written with (dataset `/schema`), so it can be checked and
documented without the program that wrote it.

## Python

```sh
pip install "git+https://github.com/OpenMMR/MMRDataFormat#subdirectory=python"
mmrformat validate run1.mmr
mmrformat tree run1.mmr
```

```python
import mmrformat as mf

f = mf.read("run1.mmr")                       # checked against the embedded schema
data = mf.get(f.tree, "/rx/data/f")           # NumPy order: [S, C, F] in the specification is (F, C, S)
fs = mf.get(f.tree, "/rx/samplingFrequency_Hz")

tree, _ = mf.coils.read_coils("setup.coils.toml")
B = mf.coils.field(tree, [[0, 0, 0.03]])      # per placement at 1 A, with magpylib (pip install "mmrformat[fields]")
```

## Julia

```julia
using Pkg; Pkg.add(url = "https://github.com/OpenMMR/MMRDataFormat", subdir = "julia")
using MMRFormat

r = readFile("run1.mmr")                      # checked against the embedded schema
data = getpath(r.tree, "/rx/data/f")          # [S, C, F] as in the specification
validate("run1.mmr")                          # problems, empty if valid
```

MMRFormat reads into plain values. MMRBase (part of MMR.jl) reads and writes the format into its data model;
its schemas are copies of the ones here.

## Versions

Format versions are independent of package versions; see [CHANGELOG.md](CHANGELOG.md). Before 1.0, 0.3.x only
adds optional nodes with defaults (a reader of 0.3 reads every 0.3.x file); 0.4 may restructure, with a migration.

## Licence

Code (`python/`, `julia/`) under the MIT licence ([LICENSE](LICENSE)). Specification, schemas and example files under
CC BY 4.0 ([LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md)).
