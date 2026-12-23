# MMR coil system, version 0.1.0

Format `mmr-coils`, version 0.1.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

The coils (and other field sources) of a setup, how they are wired into transmit and receive channels, and
what is known about their electrical behaviour. Measurement files (mmr-measurement 0.3) embed one coil system
per receive mode under /setup/fieldSystems/{receiveMode}.

The description has four parts:
- parts: each distinct physical part once (a coil shape, a conductor, a magnet), with nominal electrical values;
- placements: each physical instance of a part, its pose, and values measured on that instance;
- tx and rx: channels as weighted sums of placements;
- couplings: quantities between instances or channels (mutual inductance, feedthrough).

The tree is stored in HDF5 (groups and datasets; root attributes format and version), as a file of its own or
inside a measurement.

Conventions:
- SI units; the unit is part of the name (diameter_m, resistance_Ohm). Names without a unit are dimensionless.
- One global, right-handed frame per coil system; `frame` says where its origin and axes are.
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

Expansion. Every part expands into current loops (circles and polylines) and magnets as in magpylib; readers
may compute fields in any other way that agrees with this expansion.

## Dimensions

| Name | Meaning | Bound within |
|---|---|---|
| `NF` | frequencies of the feedthrough | the whole file |
| `NR` | frequencies of a receive response | `/rx/responses/{channel}` |
| `NT` | frequencies of a transmit response | `/tx/responses/{channel}` |
| `NV` | vertices of a polyline | `/parts/{part}` |
| `P` | placements | the whole file |
| `RX` | receive channels | the whole file |
| `TX` | transmit channels | the whole file |

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `id` | dataset | `uuid` | scalar | no | Id of the file (a UUIDv7 recommended); a dataset store identifies the file by it. Coil systems embedded in a measurement have none. |
| `name` | dataset | `string` | scalar | no, default empty | Name of the coil system. |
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
| `axis` | `float64` | [3, R] | yes | Part z axis (coil axis) in global coordinates, unit length. |
| `x` | `float64` | [3, R] | yes | Part x axis in global coordinates, unit length, orthogonal to axis. |
| `resistance_Ohm` | `float64` | [R] | no, default NaN | Measured DC resistance of this instance; NaN: not measured (use the part's nominal value). |
| `inductance_H` | `float64` | [R] | no, default NaN | Measured self-inductance of this instance; NaN: not measured. |
| `inductanceFrequency_Hz` | `float64` | [R] | no, default NaN | Frequency at which the inductance was measured. |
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
| `type` | dataset | one of: `coil`, `circle`, `polyline`, `cuboidMagnet`, `cylinderMagnet`, `dipole`, `uniformField`, `gradientField` | scalar | yes | coil: outline with a winding pack (outline, winding, optional bendRadius_m); circle: one circular loop (diameter_m, turns), centred, in the x-y plane; polyline: a conductor along vertices_m (turns); cuboidMagnet: a homogeneously polarised cuboid (dimensions_m, polarization_T), centred; cylinderMagnet: a homogeneously polarised cylinder along z (diameter_m, height_m, polarization_T), centred; dipole: a magnetic moment (moment_Am2); uniformField: a field proportional to the current, the same everywhere (field_TperA); gradientField: a field proportional to the current that grows linearly from the origin (gradient_TperAm). |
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
| `coils` | table |  |  | yes | Which placements a transmit channel drives: one row per (channel, placement); the current of the placement is factor times the channel current. |
| `responses` | group |  |  | no | Response of each transmit channel, named by the channel: DAQ output voltage per ampere of channel current. It is what generating a waveform divides by: a current I at frequency f needs the DAQ output voltage H(f)·I. A channel without a response is driven with H = 1 V/A. All channels have a response or none. |

### Table `/tx/channels`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `TX`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes | Id of the channel. |
| `maxCurrent_A` | `float64` | [R] | no, default Inf | Largest peak current the channel may carry. |

### Table `/tx/coils`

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
| `coils` | table |  |  | yes | Which placements a receive channel sums: one row per (channel, placement); the channel voltage is the sum of factor times the voltage induced in the placement. |
| `responses` | group |  |  | no | Response of each receive channel, named by the channel: voltage at the DAQ input per voltage induced in the channel. |

### Table `/rx/channels`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `RX`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes | Id of the channel. |

### Table `/rx/coils`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `channel` | `string` | [R] | yes | Id of the channel (a name in /rx/channels). |
| `placement` | `string` | [R] | yes | Id of the placement. |
| `factor` | `float64` | [R] | no, default `1.0` | Weight of the placement. |

## `/rx/responses`

Response of each receive channel, named by the channel: voltage at the DAQ input per voltage induced in the channel.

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
| `mutualInductance_H` | dataset | `float64` | [P, P] | no | Mutual inductance between placements (symmetric; the diagonal holds the self-inductances). |
| `mutualInductanceSource` | dataset | one of: `computed`, `measured` | scalar | no, default `"computed"` | Where the mutual inductances come from. |
| `feedthrough` | group |  |  | no | Measured direct coupling from transmit channels into receive channels without a sensor: voltage at the receive coil terminals (before the receive response) per transmit channel current. |
| `feedthrough_H` | dataset | `float64` | [RX, TX] | no | Direct coupling as mutual inductances between receive and transmit channels: u = −M dI/dt, i.e. −2πi f M in V/A. Used where /couplings/feedthrough is absent. |

## `/couplings/feedthrough`

Measured direct coupling from transmit channels into receive channels without a sensor: voltage at the receive coil terminals (before the receive response) per transmit channel current.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `f_Hz` | dataset | `float64` | [NF] | yes | Frequencies. |
| `re_VperA` | dataset | `float64` | [RX, TX, NF] | yes | Real part. |
| `im_VperA` | dataset | `float64` | [RX, TX, NF] | yes | Imaginary part. |

