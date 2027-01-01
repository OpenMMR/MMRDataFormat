# MMR Data Format: specification

The chapters explain the format; the generated tables in `schema/` are the node-by-node reference.

1. [Overview](01-overview.md): purpose, file types, sensor profiles, the three levels of a measurement
2. [Terms and conventions](02-conventions.md): channels, frames, segments, coordinates, units, arrays, time
3. [The measurement file](03-measurement.md): every group, walked through with the example
4. [Sensors](04-sensors.md): the common part and the profiles `mmr`, `lc`, `magnetoelastic`
5. [Field systems](05-fieldsystem.md): parts, placements, channels, responses, couplings
6. [Results](06-results.md): mode and pose estimates, measurands, derived measurements, stores
7. [Versions and compatibility](07-versions.md): version rules, earlier formats, validation

Appendix A: the schema language, [schema/README.md](../schema/README.md); the generated reference of each schema
in [schema/](../schema/).

PDF: `spec/build.sh` writes `build/mmr-data-format-spec.pdf` (pandoc, lualatex, rsvg-convert). The figures are
drawn by the scripts in `figures/` (`figures/build.sh`, matplotlib, font Kalam under the SIL Open Font License).
