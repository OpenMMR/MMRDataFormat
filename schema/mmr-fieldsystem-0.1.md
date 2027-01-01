# MMR field system, version 0.1.0

Format `mmr-fieldsystem`, version 0.1.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

Everything in a setup that generates or measures magnetic fields (coils, magnets and magnetometers), how it is
wired into transmit and receive channels, and what is known about its electrical behaviour. Measurement files (mmr-measurement 0.3) embed one field system
per receive mode under /setup/fieldSystems/{receiveMode}.

The description has four parts:
- parts: each distinct physical part once (a coil shape, a conductor, a magnet, a magnetometer), with nominal values;
- placements: each physical instance of a part, its pose, and values measured on that instance;
- tx and rx: channels, and which placements each drives or sums (wiring);
- couplings: quantities between instances or channels (mutual inductance, feedthrough).

The tree is stored in HDF5 (groups and datasets; root attributes format and version), as a file of its own or
inside a measurement.

Conventions:
- SI units; the unit is part of the name (diameter_m, resistance_Ohm). Names without a unit are dimensionless.
- One global, right-handed frame per field system; `frame` says where its origin and axes are.
- A part has its own frame. A placement puts it at position_m with its z axis along `axis` and its x axis along
  `x` (orthogonal to axis); R = [x, axis × x, axis] maps part to global coordinates.
- A coil's axis is its part z axis. A positive current gives a positive field along +z at the coil centre.
- Shapes are given in Julia (column-major) order; NumPy sees them reversed. Complex values are stored as real
  and imaginary part, phasor convention x(t) = Re(X exp(iωt)).
- A quantity over frequency is interpolated linearly in its complex value and held at the nearest end value
  outside the frequency range; given at a single frequency, it is the same at all frequencies.

Coil parts. A coil is an outline in the part's x-y plane with a winding pack around it:
- outline: a circle (diameter_m) or a rectangle (size_m = [a, b], a along x, b along y, cornerRadius_m,
  innerCornerRadius_m); these are the outer dimensions of the winding pack;
- winding: width_m (radial, inwards from the outline), height_m (along z, centred on z = 0), layers =
  [n_radial, n_axial] and turns. Layer (i, j), counted from 1, is the outline shrunk by (i − 1/2)·width_m/n_radial
  (the corner radius shrinks by the same amount, not below 0; with innerCornerRadius_m it goes linearly from
  cornerRadius_m at the outline to innerCornerRadius_m at depth width_m) at z = (j − 1/2)·height_m/n_axial − height_m/2, and
  carries turns/(n_radial·n_axial) ampere-turns per ampere. A flat spiral is height_m = 0, layers = [turns, 1];
- bendRadius_m (rectangles only): side b is bent onto a cylinder parallel to x with radius |bendRadius_m| whose
  axis lies at z = −bendRadius_m; b is the arc length. A point (x, y, z) of the flat layer goes to
  (x, ρ sin(y/ρ), z − ρ(1 − cos(y/ρ))) with ρ = bendRadius_m. Every layer keeps the same bending radius.

Magnetometers. A magnetometer part measures the flux density B, where a coil measures its change in time. The
output voltage of a placement is u = S · B·n + u0 (measures = component) or u = S · |B| + u0 (measures = magnitude),
with B the flux density at the origin of the part frame (or its mean over size_m), n the part z axis, S
sensitivity_VperT and u0 offset_V; over frequency S is multiplied by the relative response. One part is one
sensitive axis: a magnetometer with several axes is one placement per axis, each where and as its element sits; a
gradiometer is a channel that sums two placements with the factors 1 and −1. An instrument that delivers the field
itself (digital output in tesla) has the sensitivity 1 V/T: its samples in volts are teslas.

Expansion. Every part that generates a field expands into current loops (circles and polylines) and magnets as in
magpylib; readers may compute fields in any other way that agrees with this expansion. Magnetometers generate none.

## Dimensions

| Name | Meaning | Bound within |
|---|---|---|
| `NF` | frequencies of the feedthrough | the whole file |
| `NM` | frequencies of the relative response of a magnetometer | `/parts/{part}` |
| `NR` | frequencies of a receive response | `/rx/responses/{channel}` |
| `NT` | frequencies of a transmit response | `/tx/responses/{channel}` |
| `NV` | vertices of a polyline | `/parts/{part}` |
| `P` | placements | the whole file |
| `RX` | receive channels | the whole file |
| `TX` | transmit channels | the whole file |

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `id` | dataset | `uuid` | scalar | no | Id of the file (a UUIDv7 recommended); a dataset store identifies the file by it. Field systems embedded in a measurement have none. |
| `name` | dataset | `string` | scalar | no, default empty | Name of the field system. |
| `frame` | dataset | `string` | scalar | no, default empty | Where the origin and the axes of the global frame are, e.g. "centre of the array plane, z towards the sample". |
| `hints` | dataset | `toml` | scalar | no | Non-normative hints for programs about the whole system (e.g. settings of the program that wrote it). |
| `workingVolume` | group |  |  | no | Box in which sensors are expected; for plots and grids. |
| `parts` | group |  |  | yes | Each distinct physical part once, named by its id. |
| `placements` | table |  |  | yes | Each physical instance of a part, one row each. |
| `tx` | group |  |  | no | Transmit channels. |
| `rx` | group |  |  | no | Receive channels. |
| `couplings` | group |  |  | no | Quantities between placements or channels. |

### Table `/placements`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `P`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes | Id of the placement, unique; channels refer to it. |
| `part` | `string` | [R] | yes | Id of the part (a key of /parts). |
| `position_m` | `float64` | [3, R] | yes | Origin of the part frame in global coordinates. |
| `axis` | `float64` | [3, R] | yes | Part z axis (coil axis, sensitive axis of a magnetometer) in global coordinates, unit length. |
| `x` | `float64` | [3, R] | yes | Part x axis in global coordinates, unit length, orthogonal to axis. |
| `resistance_Ohm` | `float64` | [R] | no, default NaN | Measured DC resistance of this instance; NaN: not measured (use the part's nominal value). |
| `inductance_H` | `float64` | [R] | no, default NaN | Measured self-inductance of this instance; NaN: not measured. |
| `inductanceFrequency_Hz` | `float64` | [R] | no, default NaN | Frequency at which the inductance was measured. |
| `sensitivity_VperT` | `float64` | [R] | no, default NaN | Measured sensitivity of this magnetometer; NaN: not measured (use the part's value) or not a magnetometer. |
| `offset_V` | `float64` | [R] | no, default NaN | Measured output of this magnetometer without a field; NaN: not measured (use the part's value) or not a magnetometer. |
| `measuredOn` | `string` | [R] | no, default empty | Date of the measurement (ISO 8601), empty if none. |

## `/workingVolume`

Box in which sensors are expected; for plots and grids.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `centre_m` | dataset | `float64` | [3] | yes | Centre of the box. |
| `size_m` | dataset | `float64` | [3] | yes | Edge lengths of the box along x, y, z. |

## `/parts`

Each distinct physical part once, named by its id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{part}` | group |  |  | yes | One part. Which of the nodes below it has depends on `type`. |

## `/parts/{part}`

One part. Which of the nodes below it has depends on `type`.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `type` | dataset | one of: `coil`, `circle`, `polyline`, `cuboidMagnet`, `cylinderMagnet`, `dipole`, `uniformField`, `gradientField`, `magnetometer` | scalar | yes | coil: outline with a winding pack (outline, winding, optional bendRadius_m); circle: one circular loop (diameter_m, turns), centred, in the x-y plane; polyline: a conductor along vertices_m (turns); cuboidMagnet: a homogeneously polarised cuboid (dimensions_m, polarization_T), centred; cylinderMagnet: a homogeneously polarised cylinder along z (diameter_m, height_m, polarization_T), centred; dipole: a magnetic moment (moment_Am2); uniformField: a field proportional to the current, the same everywhere (field_TperA); gradientField: a field proportional to the current that grows linearly from the origin (gradient_TperAm); magnetometer: one sensitive axis of an instrument that measures the field (magnetometer); only in receive channels. |
| `outline` | group |  |  | no | coil: the outer outline of the winding pack in the part's x-y plane. |
| `winding` | group |  |  | no | coil: the winding pack. |
| `bendRadius_m` | dataset | `float64` | scalar | no, default `0.0` | coil with a rectangular outline: bending radius of side b (saddle coils); 0 is flat. |
| `diameter_m` | dataset | `float64` | scalar | no | circle, cylinderMagnet: diameter. |
| `turns` | dataset | `float64` | scalar | no, default `1.0` | circle, polyline: number of turns. |
| `vertices_m` | dataset | `float64` | [3, NV] | no | polyline: points the conductor passes through, in part coordinates; current flows from the first to the last. |
| `dimensions_m` | dataset | `float64` | [3] | no | cuboidMagnet: edge lengths along x, y, z. |
| `height_m` | dataset | `float64` | scalar | no | cylinderMagnet: height along z. |
| `polarization_T` | dataset | `float64` | [3] | no | cuboidMagnet, cylinderMagnet: magnetic polarisation J = μ0·M in part coordinates. |
| `moment_Am2` | dataset | `float64` | [3] | no | dipole: magnetic moment in part coordinates. |
| `field_TperA` | dataset | `float64` | [3] | no | uniformField: field per ampere in part coordinates. |
| `gradient_TperAm` | dataset | `float64` | [3, 3] | no | gradientField: G[i, j] = ∂B_i/∂x_j per ampere, in part coordinates; B = G·x. |
| `magnetometer` | group |  |  | no | magnetometer: what it measures and how its output follows the field. Sensitivity and offset measured on an instance are in /placements. |
| `nominal` | group |  |  | no | Nominal electrical values of the part (computed or from a datasheet); measured values of an instance are in /placements. |
| `hints` | dataset | `toml` | scalar | no | Non-normative hints for programs (display colour, discretisation, resistivity, fill factor). |

## `/parts/{part}/outline`

coil: the outer outline of the winding pack in the part's x-y plane.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `shape` | dataset | one of: `circle`, `rectangle` | scalar | yes | Form of the outline. |
| `diameter_m` | dataset | `float64` | scalar | no, default NaN | circle: outer diameter. |
| `size_m` | dataset | `float64` | [2] | no, default NaN (all entries) | rectangle: outer side lengths a (along x) and b (along y). |
| `cornerRadius_m` | dataset | `float64` | scalar | no, default `0.0` | rectangle: outer corner radius; b/2 gives a racetrack. |
| `innerCornerRadius_m` | dataset | `float64` | scalar | no, default NaN | rectangle: corner radius at the inner edge of the winding pack (depth width_m); the radius of a layer goes linearly from cornerRadius_m to it. NaN: the corner radius shrinks with the outline. |

## `/parts/{part}/winding`

coil: the winding pack.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `turns` | dataset | `float64` | scalar | yes | Number of turns (may be fractional for an equivalent description). |
| `width_m` | dataset | `float64` | scalar | no, default `0.0` | Radial width of the pack, inwards from the outline. |
| `height_m` | dataset | `float64` | scalar | no, default `0.0` | Height of the pack along z, centred on z = 0. |
| `layers` | dataset | `int64` | [2] | no, default `[1, 1]` | Number of radial and axial layers the turns are distributed over. |

## `/parts/{part}/magnetometer`

magnetometer: what it measures and how its output follows the field. Sensitivity and offset measured on an instance are in /placements.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `principle` | dataset | one of (or other): `fluxgate`, `hall`, `magnetoresistive`, `opticallyPumped`, `squid`, `magnetoelectric`, `nvCentre`, `unknown` | scalar | no, default `"unknown"` | How it works. Information only: the other nodes say all that is needed to use its samples. |
| `model` | dataset | `string` | scalar | no, default empty | Manufacturer and model. |
| `measures` | dataset | one of: `component`, `magnitude` | scalar | no, default `"component"` | component: B along the part z axis; magnitude: \|B\| (scalar magnetometers), independent of the orientation. |
| `sensitivity_VperT` | dataset | `float64` | scalar | yes | Output voltage per tesla; negative if the output falls with the field. 1 for an instrument that delivers teslas. |
| `offset_V` | dataset | `float64` | scalar | no, default `0.0` | Output voltage without a field. |
| `range_T` | dataset | `float64` | scalar | no, default Inf | Largest field (absolute value) measured without saturation. |
| `noise_TperSqrtHz` | dataset | `float64` | scalar | no, default NaN | Amplitude density of the noise, as field, in the white part of its spectrum. |
| `bandwidth_Hz` | dataset | `float64` | scalar | no, default NaN | Frequency at which the output has fallen by 3 dB. Information only: the node response says how the output depends on frequency. |
| `size_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` | Edge lengths of the sensing volume along x, y, z, centred on the part origin; the output follows the mean over it. 0: a point. |
| `response` | group |  |  | no | Output over frequency relative to sensitivity_VperT (1: as the sensitivity states). Absent: 1 at all frequencies. Electronics behind the instrument belong to the receive response of the channel. |

## `/parts/{part}/magnetometer/response`

Output over frequency relative to sensitivity_VperT (1: as the sensitivity states). Absent: 1 at all frequencies. Electronics behind the instrument belong to the receive response of the channel.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `f_Hz` | dataset | `float64` | [NM] | yes | Frequencies. |
| `re` | dataset | `float64` | [NM] | yes | Real part. |
| `im` | dataset | `float64` | [NM] | yes | Imaginary part. |

## `/parts/{part}/nominal`

Nominal electrical values of the part (computed or from a datasheet); measured values of an instance are in /placements.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `resistance_Ohm` | dataset | `float64` | scalar | no, default NaN | DC resistance. |
| `inductance_H` | dataset | `float64` | scalar | no, default NaN | Self-inductance. |
| `source` | dataset | one of: `computed`, `datasheet`, `unknown` | scalar | no, default `"unknown"` | Where the nominal values come from. |

## `/tx`

Transmit channels.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `channels` | table |  |  | yes | Transmit channels in order, one row each. |
| `wiring` | table |  |  | yes | Which placements a transmit channel drives: one row per (channel, placement); the current of the placement is factor times the channel current. |
| `responses` | group |  |  | no | Response of each transmit channel, named by the channel: DAQ output voltage per ampere of channel current. It is what generating a waveform divides by: a current I at frequency f needs the DAQ output voltage H(f)·I. A channel without a response is driven with H = 1 V/A. All channels have a response or none. |

### Table `/tx/channels`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `TX`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes | Id of the channel. |
| `maxCurrent_A` | `float64` | [R] | no, default Inf | Largest peak current the channel may carry. |

### Table `/tx/wiring`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `channel` | `string` | [R] | yes | Id of the channel (a name in /tx/channels). |
| `placement` | `string` | [R] | yes | Id of the placement. |
| `factor` | `float64` | [R] | no, default `1.0` | Current in the placement per channel current (negative: reversed). |

## `/tx/responses`

Response of each transmit channel, named by the channel: DAQ output voltage per ampere of channel current. It
is what generating a waveform divides by: a current I at frequency f needs the DAQ output voltage H(f)·I. A
channel without a response is driven with H = 1 V/A. All channels have a response or none.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{channel}` | group |  |  | yes | Response of one channel. `kind` says how it is given: - constant: one complex value at all frequencies (f_Hz, re, im with a single entry; the frequency is ignored); - measured: values over frequency (f_Hz, re, im), interpolated as stated above; - model: a voltage amplifier of gain gain_VperV driving the channel's resistance and inductance, H(f) = (resistance_Ohm + 2πi f inductance_H) / gain_VperV. |

## `/tx/responses/{channel}`

Response of one channel. `kind` says how it is given:
- constant: one complex value at all frequencies (f_Hz, re, im with a single entry; the frequency is ignored);
- measured: values over frequency (f_Hz, re, im), interpolated as stated above;
- model: a voltage amplifier of gain gain_VperV driving the channel's resistance and inductance,
  H(f) = (resistance_Ohm + 2πi f inductance_H) / gain_VperV.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `kind` | dataset | one of: `constant`, `measured`, `model` | scalar | no, default `"measured"` | How the response is given. |
| `f_Hz` | dataset | `float64` | [NT] | no | Frequencies (constant and measured). |
| `re` | dataset | `float64` | [NT] | no | Real part (constant and measured). |
| `im` | dataset | `float64` | [NT] | no | Imaginary part (constant and measured). |
| `resistance_Ohm` | dataset | `float64` | scalar | no | Resistance of the channel: coils, cables and amplifier output (model). |
| `inductance_H` | dataset | `float64` | scalar | no | Inductance of the channel (model). |
| `gain_VperV` | dataset | `float64` | scalar | no | Voltage gain of the amplifier: channel voltage per DAQ output voltage (model). |
| `unit` | dataset | `string` | scalar | no, default `"V/A"` | Unit of the response. |

## `/rx`

Receive channels.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `channels` | table |  |  | yes | Receive channels in order, one row each. |
| `wiring` | table |  |  | yes | Which placements a receive channel sums: one row per (channel, placement); the channel voltage is the sum of factor times the voltage of the placement (induced in a coil, or the output of a magnetometer). |
| `responses` | group |  |  | no | Response of each receive channel, named by the channel: voltage at the DAQ input per channel voltage (see /rx/wiring). |

### Table `/rx/channels`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `RX`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes | Id of the channel. |

### Table `/rx/wiring`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `channel` | `string` | [R] | yes | Id of the channel (a name in /rx/channels). |
| `placement` | `string` | [R] | yes | Id of the placement. |
| `factor` | `float64` | [R] | no, default `1.0` | Weight of the placement. |

## `/rx/responses`

Response of each receive channel, named by the channel: voltage at the DAQ input per channel voltage (see /rx/wiring).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{channel}` | group |  |  | yes | Response of one channel. `kind` says how it is given: constant (one complex value at all frequencies; f_Hz, re, im with a single entry, the frequency is ignored) or measured (values over frequency, interpolated as stated above). |

## `/rx/responses/{channel}`

Response of one channel. `kind` says how it is given: constant (one complex value at all frequencies; f_Hz,
re, im with a single entry, the frequency is ignored) or measured (values over frequency, interpolated as
stated above).

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `kind` | dataset | one of: `constant`, `measured` | scalar | no, default `"measured"` | How the response is given. |
| `f_Hz` | dataset | `float64` | [NR] | yes | Frequencies. |
| `re` | dataset | `float64` | [NR] | yes | Real part. |
| `im` | dataset | `float64` | [NR] | yes | Imaginary part. |
| `unit` | dataset | `string` | scalar | no, default `"V/V"` | Unit of the response. |

## `/couplings`

Quantities between placements or channels.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `mutualInductance_H` | dataset | `float64` | [P, P] | no | Mutual inductance between placements (symmetric; the diagonal holds the self-inductances; 0 for placements without a conductor). |
| `mutualInductanceSource` | dataset | one of: `computed`, `measured` | scalar | no, default `"computed"` | Where the mutual inductances come from. |
| `feedthrough` | group |  |  | no | Measured direct coupling from transmit channels into receive channels without a sensor: channel voltage (before the receive response) per transmit channel current. |
| `feedthrough_H` | dataset | `float64` | [RX, TX] | no | Direct coupling as mutual inductances between receive and transmit channels: u = −M dI/dt, i.e. −2πi f M in V/A; for receive channels of coils only. Used where /couplings/feedthrough is absent. |

## `/couplings/feedthrough`

Measured direct coupling from transmit channels into receive channels without a sensor: channel voltage (before the receive response) per transmit channel current.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `f_Hz` | dataset | `float64` | [NF] | yes | Frequencies. |
| `re_VperA` | dataset | `float64` | [RX, TX, NF] | yes | Real part. |
| `im_VperA` | dataset | `float64` | [RX, TX, NF] | yes | Imaginary part. |

