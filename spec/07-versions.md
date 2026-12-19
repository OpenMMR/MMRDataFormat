# 7 Versions and compatibility

## 7.1 Version numbers

Each schema has its own version: the measurement and processing formats (0.3), the coil system (0.1), and
each sensor profile (0.1). A file's root attributes `format` and `version` name its format and the exact
version it was written with (`0.3.0`); a mounted schema (profile or coil system) is named by its own version
in the mount point and carried in `/subschemas`. Format versions are independent of the versions of the
programs that read or write them.

A schema of version 0.3 reads every file of version 0.3.x. The rules:

- **Patch versions** (0.3.x) only add optional nodes or table columns, each marked with the version that
  added it and a default, and values of open enumerations. An older reader keeps the new nodes as unknown and
  still reads the file; a newer reader fills in defaults for nodes an older file lacks.
- **Minor versions before 1.0** (0.4) may rename and restructure. Readers migrate older files.
- **From 1.0 on**, minor versions are additive and major versions breaking.

## 7.2 Published data

A published data set freezes the format versions its files follow, and names them. The specification of each
version gets its own DOI, and every file carries the text of its schemas, so a file can be read
and checked even when the specification has moved on.

## 7.3 Earlier formats

Files written by the predecessors of the current software are called 0.1 and 0.2. They are not described by a
schema. MMRBase (part of MMR.jl) reads them and writes 0.3, so older measurements can be converted.

## 7.4 Validation

A file is valid if it follows its schema and every schema it mounts:

1. `format` and `version` at the root name the schema's format and a version of the same major and minor number.
2. Every required node is present for every instance of its parent; nodes added after the file's version are
   not required.
3. Values have the element type of their node; strings of a closed enumeration are among its values.
4. Arrays have the number of dimensions of their shape, fixed sizes match, and every named dimension has one
   length within its scope.
5. All columns of a table have the same number of rows.
6. Nodes the schema does not know are allowed and kept.
7. The content of every mount point follows the schema it mounts, by the same rules.

Beyond these rules the coil readers (`readCoils` in Julia, `coils.read_coils` in Python) check references
inside a coil system: that the parts, channels and placements that rows name exist. The validators of this
repository report every problem with its full path:

```sh
mmrdataformat validate run1.mmr
```

```julia
validate("run1.mmr")    # empty if valid
```
