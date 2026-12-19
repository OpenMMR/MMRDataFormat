# MMR Data Format: specification

The chapters explain the format; the generated tables in `schema/` are the node-by-node reference.

1. [Overview](01-overview.md): purpose, file types, sensor profiles, the three levels of a measurement
2. [Terms and conventions](02-conventions.md): channels, frames, segments, coordinates, units, arrays, time
3. [The measurement file](03-measurement.md): every group, walked through with the example
4. Sensors: the common core and the profiles `mmr`, `lc`, `magnetoelastic` (to be written)
5. Coil systems: parts, placements, channels, responses (to be written)
6. Processings (to be written)
7. Versions and compatibility (to be written)

Appendix A: the schema language, [schema/README.md](../schema/README.md); the generated reference of each schema
in [schema/](../schema/).

PDF: `spec/build.sh` writes `build/mmr-data-format-spec.pdf` (pandoc and lualatex).
