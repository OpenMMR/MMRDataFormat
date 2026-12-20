# MMR processing file, version 0.3.0

Format `mmr-processing`, version 0.3.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

Processings of one measurement: what an algorithm estimated from it, with the complete configuration
that produced the estimates. The file `<name>.processings.h5` lies next to the measurement file
`<name>.mmr`; the measurement file is never changed after it was written. A processing names its
measurement by id, and may build on an earlier processing (parent).

Estimates are tables with one row per (sensor, mode, frame), (sensor, frame) or (sensor, quantity,
frame). Values an algorithm produces beyond the fixed columns go to a table `extra` of (row, name, value)
next to the estimates, with the unit in the name.

Conventions as in the measurement file: SI units in the names, shapes in Julia order, indices from 0,
times on the measurement clock, strings variable-length UTF-8. Flags are a list of names separated by commas ("" for none).

## Dimensions

| Name | Meaning | Bound within |
|---|---|---|
| `NF` | frames processed | `/processings/{processing}` |

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `processings` | group |  |  | yes | One group per processing, named by its id (UUID). |

## `/processings`

One group per processing, named by its id (UUID).

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{processing}` | group |  |  | yes | One run of an algorithm on (part of) the measurement. |

## `/processings/{processing}`

One run of an algorithm on (part of) the measurement.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `measurement` | dataset | `uuid` | scalar | yes | Id of the measurement (/measurement/id of the measurement file). |
| `measurementHash` | dataset | `string` | scalar | no, default empty | Hash of the measurement file, if the producer computed one. |
| `parent` | dataset | `uuid` | scalar | no | Processing this one builds on (e.g. tracking on top of a frequency estimate). |
| `created` | dataset | `datetime` | scalar | yes | When the processing was made (UTC). |
| `method` | dataset | `string` | scalar | yes | Name of the method, in words or as the program calls it. |
| `configuration` | dataset | `toml` | scalar | yes | Complete configuration of the algorithm: enough to run it again on the same data. |
| `frames` | dataset | `int64` | [NF] | yes | Frames of the measurement that were processed (index in the sequence). |
| `modes` | group |  |  | no | Estimates per (sensor, mode, frame). |
| `poses` | group |  |  | no | Pose estimates per (sensor, frame). |
| `sensing` | table |  |  | no | Measurands derived from the modes (temperature, pressure, viscosity …), one row per (sensor, quantity, frame). |
| `provenance` | group |  |  | yes | Software that produced the processing. |

### Table `/processings/{processing}/sensing`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `sensor` | `string` | [R] | yes |  |
| `quantity` | `string` | [R] | yes |  |
| `frame` | `int64` | [R] | yes |  |
| `time_s` | `float64` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |
| `unit` | `string` | [R] | yes | SI symbol of the value. |
| `uncertainty` | `float64` | [R] | no, default NaN | Standard uncertainty; NaN if not estimated. |
| `flags` | `string` | [R] | no, default empty |  |

## `/processings/{processing}/modes`

Estimates per (sensor, mode, frame).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `estimates` | table |  |  | yes | One row per (sensor, mode, frame). |
| `projections` | table |  |  | no | Amplitude of each component of the signal basis (e.g. v and u for torsion) in each RX channel, per mode estimate: the per-channel signature tracking uses. |
| `extra` | table |  |  | no | Further values per mode estimate by name (phase psi0_rad, cost per degree of freedom …). |

### Table `/processings/{processing}/modes/estimates`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `sensor` | `string` | [R] | yes |  |
| `mode` | `string` | [R] | yes |  |
| `frame` | `int64` | [R] | yes |  |
| `time_s` | `float64` | [R] | yes | Time the estimate refers to. |
| `fNat_Hz` | `float64` | [R] | yes | Natural frequency. |
| `fInst_Hz` | `float64` | [R] | no, default NaN | Instantaneous frequency (large amplitudes lower it); NaN if not estimated. |
| `lambda_per_s` | `float64` | [R] | no, default NaN | Decay rate of the amplitude; NaN if not estimated. |
| `amplitude` | `float64` | [R] | no, default NaN | Amplitude of the modal coordinate, in the unit of the mode; NaN if not estimated. |
| `cov` | `float64` | [3, 3, R] | no, default NaN (all entries) | Covariance of (fNat_Hz, lambda_per_s, amplitude); NaN if not estimated. |
| `flags` | `string` | [R] | no, default empty | E.g. lowSNR, notConverged, outsideBand. |

### Table `/processings/{processing}/modes/projections`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes | Row of the estimates table. |
| `channel` | `string` | [R] | yes |  |
| `basis` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes | In V. |

### Table `/processings/{processing}/modes/extra`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes |  |
| `name` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |

## `/processings/{processing}/poses`

Pose estimates per (sensor, frame).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `estimates` | table |  |  | yes | Pose of the sensor frame in the setup frame, one row per (sensor, frame). |
| `extra` | table |  |  | no | Further values per pose estimate by name (line amplitudes, relative residual …). |

### Table `/processings/{processing}/poses/estimates`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `sensor` | `string` | [R] | yes |  |
| `frame` | `int64` | [R] | yes |  |
| `time_s` | `float64` | [R] | yes |  |
| `position_m` | `float64` | [3, R] | yes |  |
| `u` | `float64` | [3, R] | yes |  |
| `v` | `float64` | [3, R] | yes |  |
| `cov` | `float64` | [6, 6, R] | no | Covariance of position (m) and rotation vector (rad) in the tangent space; absent if not estimated. |
| `flags` | `string` | [R] | no, default empty |  |

### Table `/processings/{processing}/poses/extra`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes |  |
| `name` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |

## `/processings/{processing}/provenance`

Software that produced the processing.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `software` | dataset | `string` | scalar | no, default empty | The program that wrote the file, with its version (e.g. `mytool 1.2.0`); empty if not recorded. |
| `host` | dataset | `string` | scalar | no, default empty |  |
| `configHash` | dataset | `string` | scalar | no, default empty |  |
| `packages` | table |  |  | no |  |

### Table `/processings/{processing}/provenance/packages`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes |  |
| `version` | `string` | [R] | yes |  |

