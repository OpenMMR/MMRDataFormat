# MMR results file, version 0.3.0

Format `mmr-results`, version 0.3.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

Results of measurements: what an algorithm estimated from them, with the complete configuration that produced the
estimates. A results file has its own id and holds any number of results; each result names its measurement by
id and may build on an earlier result (parent). Measurement files are never changed after they were written: results
go to files of their own. In a plain folder the results of `<name>.mmr` are conventionally in `<name>.results.mmr`;
in a dataset store they lie in the experiment's `processed/` folder under any name. Every file of the format has the
extension `.mmr`; its kind is the root attribute `format`.

Estimates are tables with one row per (sensor, mode, frame), (sensor, frame) or (sensor, quantity,
frame). Values an algorithm produces beyond the fixed columns go to a table `extra` of (row, name, value)
next to the estimates, with the unit in the name.

Conventions as in the measurement file: SI units in the names, shapes in Julia order, indices from 0,
times on the measurement clock, strings variable-length UTF-8. Flags are a list of names separated by commas ("" for none).

## Dimensions

| Name | Meaning | Bound within |
|---|---|---|
| `NF` | frames the result covers | `/results/{result}` |

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `id` | dataset | `uuid` | scalar | yes | Id of the file (a UUIDv7 recommended); a dataset store identifies the file by it. |
| `results` | group |  |  | yes | One group per result, named by its id (UUID). |

## `/results`

One group per result, named by its id (UUID).

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{result}` | group |  |  | yes | One run of an algorithm on (part of) a measurement. |

## `/results/{result}`

One run of an algorithm on (part of) a measurement.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `measurement` | dataset | `uuid` | scalar | yes | Id of the measurement (/measurement/id of the measurement file). |
| `measurementHash` | dataset | `string` | scalar | no, default empty | Hash of the measurement file, if the producer computed one. |
| `parent` | dataset | `uuid` | scalar | no | Result this one builds on (e.g. tracking on top of a frequency estimate). |
| `created` | dataset | `datetime` | scalar | yes | When the result was made (UTC). |
| `method` | dataset | `string` | scalar | yes | Name of the method, in words or as the program calls it. |
| `configuration` | dataset | `toml` | scalar | yes | Complete configuration of the algorithm: enough to run it again on the same data. |
| `frames` | dataset | `int64` | [NF] | yes | Frames of the measurement that were processed (index in the sequence). |
| `modes` | group |  |  | no | Estimates per (sensor, mode, frame). |
| `poses` | group |  |  | no | Pose estimates per (sensor, frame). |
| `sensing` | table |  |  | no | Measurands derived from the modes (temperature, pressure, viscosity …), one row per (sensor, quantity, frame). |
| `provenance` | group |  |  | yes | Software that produced the result. |

### Table `/results/{result}/sensing`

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

## `/results/{result}/modes`

Estimates per (sensor, mode, frame).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `estimates` | table |  |  | yes | One row per (sensor, mode, frame). |
| `projections` | table |  |  | no | Amplitude of each component of the signal basis (e.g. v and u for torsion) in each RX channel, per mode estimate: the per-channel signature tracking uses. |
| `extra` | table |  |  | no | Further values per mode estimate by name (phase psi0_rad, cost per degree of freedom …). |

### Table `/results/{result}/modes/estimates`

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

### Table `/results/{result}/modes/projections`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes | Row of the estimates table. |
| `channel` | `string` | [R] | yes |  |
| `basis` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes | In V. |

### Table `/results/{result}/modes/extra`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes |  |
| `name` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |

## `/results/{result}/poses`

Pose estimates per (sensor, frame).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `estimates` | table |  |  | yes | Pose of the sensor frame in the setup frame, one row per (sensor, frame). |
| `extra` | table |  |  | no | Further values per pose estimate by name (line amplitudes, relative residual …). |

### Table `/results/{result}/poses/estimates`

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

### Table `/results/{result}/poses/extra`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `row` | `int64` | [R] | yes |  |
| `name` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |

## `/results/{result}/provenance`

Software that produced the result.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `software` | dataset | `string` | scalar | no, default empty | The program that wrote the file, with its version (e.g. `mytool 1.2.0`); empty if not recorded. |
| `host` | dataset | `string` | scalar | no, default empty |  |
| `configHash` | dataset | `string` | scalar | no, default empty |  |
| `packages` | table |  |  | no |  |

### Table `/results/{result}/provenance/packages`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes |  |
| `version` | `string` | [R] | yes |  |

