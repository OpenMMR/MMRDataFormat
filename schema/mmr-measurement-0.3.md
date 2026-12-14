# MMR measurement file, version 0.3.0

Format `mmr-measurement`, version 0.3.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

One measurement with magneto-mechanical resonators (MMRs): the setup, the sensors and their placement,
the planned sequence, what the transmitter was commanded to send, what was measured (receive data and
monitored TX currents), and when each frame was taken.

A measurement is described on three levels that may differ:
1. Planned: the sequence (/sequence) as it was written, with frame types, the frame pattern and the TX program.
2. Commanded: what each TX and static channel was told to send, frame by frame (/tx). It differs from the
   plan where a controller changed amplitudes, phases or frequencies, or where sensor tones were resolved
   to the natural frequencies of the sensors measured.
3. Measured: the receive samples (/rx/data), the TX currents where a monitor exists (/rx/monitor), and the
   actual timing of the frames (/rx/frames, /events). Frames that were lost have no row in /rx/frames.

What is known about the sensors is stated once, in /scene, with its source and uncertainty: poses (from a
simulation, a robot, by hand), mode parameters (from a calibration, a datasheet, a simulation) and, in
simulations, the motion of the modes. Which of it an algorithm may use and which serves only to judge its
result is decided by the processing, not by the file. Raw readings of instruments (a robot's poses in its
own frame, at its own times) are auxiliary streams (/aux); /scene holds what is derived from them in the
setup frame on the measurement clock.

Conventions:
- SI units; the unit is part of the name (f_Hz, start_s, current_A). Names without a unit are dimensionless
  or carry their unit in an attribute `unit` (auxiliary streams).
- Shapes are given in Julia (column-major) order, first index fastest. C and NumPy see them reversed:
  data of shape [S, C, F] is data[f, c, s] in NumPy.
- Indices stored in the file (frames, rows, segments, waveforms) count from 0.
- Times are seconds on the measurement clock, which starts at /measurement/start.
- Rotations are given by the unit vectors u and v of the sensor frame's first two axes in the setup frame;
  the third axis is u × v.
- Lists of named things (frame types, sensors, bodies, modes, channels) are groups named by their id; an
  attribute `order` gives their position in the list where it matters.
- Strings (also those of the types uuid, datetime and toml) are variable-length UTF-8 strings.

## Dimensions

| Name | Meaning | Bound within |
|---|---|---|
| `A` | actuator channels of the controller | the whole file |
| `C` | RX channels | the whole file |
| `CH` | channels of a sampled transfer function | `/setup/transferFunctions/{name}` |
| `D` | decimations the DAQ allows | the whole file |
| `F` | recorded frames of one frame type | `/rx/data/{frameType}` |
| `FM` | recorded frames of one frame type (monitor) | `/rx/monitor/{frameType}` |
| `K` | currents of a static program (1, or one per frame) | `/sequence/static/{channel}` |
| `M` | monitor channels (TX currents recorded alongside the receive data) | the whole file |
| `N` | samples of an auxiliary stream | `/aux/{channel}` |
| `NFq` | frequencies of a sampled transfer function | `/setup/transferFunctions/{name}` |
| `P` | entries of the frame pattern | the whole file |
| `Q` | stored TX samples of all `samples` waveforms | the whole file |
| `S` | stored samples per frame of one frame type | `/rx/data/{frameType}` |
| `SM` | stored samples per frame of one frame type (monitor) | `/rx/monitor/{frameType}` |
| `T` | poses of a sensor (1 for a fixed pose) | `/scene/sensors/{sensor}/pose` |
| `TM` | samples of the motion of a mode | `/scene/sensors/{sensor}/motion/{mode}` |
| `V` | components of one value of an auxiliary stream (1 for a scalar) | `/aux/{channel}` |

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `measurement` | group |  |  | yes | Identity of the measurement. |
| `setup` | group |  |  | yes | The hardware: channels, DAQ and field systems. Same content as a setup file of the configuration. |
| `scene` | group |  |  | yes | The sensors in the setup. |
| `sequence` | group |  |  | yes | The plan as it was written (level 1). Frames follow the pattern cyclically up to numFrames. A frame consists of segments; in each, the TX channels drive or not and the receiver records, blanks or is off. |
| `tx` | group |  |  | yes | Level 2: what the TX and static channels were commanded to send. A row of /tx/commanded holds from sample `sample` of its segment in its frame on, until a later row for the same (channel, frameType, segment); the rows at frame 0 state the start. The waveform of a segment not listed is off. |
| `rx` | group |  |  | yes | Level 3: what was measured, and when. |
| `aux` | group |  |  | no | Readings of auxiliary instruments, one group per channel of /setup/auxChannels. |
| `events` | table |  |  | no | Things that happened: triggers, lost frames, control switched on or off, marks set by the operator. |
| `provenance` | group |  |  | yes | Software and configuration that produced the file. |

### Table `/events`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `time_s` | `float64` | [R] | yes |  |
| `frame` | `int64` | [R] | no, default `-1` | Frame concerned; −1 if none. |
| `kind` | one of (or other): `trigger`, `frameLost`, `controlOn`, `controlOff`, `userMark` | [R] | yes |  |
| `payload` | `toml` | [R] | yes | Details, free-form (empty if none). |

## `/measurement`

Identity of the measurement.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `id` | dataset | `uuid` | scalar | yes | Unique id; processings refer to it. |
| `start` | dataset | `datetime` | scalar | yes | Start of the measurement clock (UTC, ISO 8601). |
| `operator` | dataset | `string` | scalar | no, default empty | Who measured. |
| `notes` | dataset | `string` | scalar | no, default empty | Free text. |
| `system` | dataset | `string` | scalar | no, default empty | Name of the sensing system (configuration) the measurement was taken with. |

## `/setup`

The hardware: channels, DAQ and field systems. Same content as a setup file of the configuration.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@id` | attribute | `string` | scalar | yes |  |
| `@name` | attribute | `string` | scalar | no, default empty |  |
| `@version` | attribute | `string` | scalar | no, default empty |  |
| `daq` | group |  |  | yes | The data acquisition. |
| `txChannels` | table |  |  | yes | TX channels (drive coils), one row each. |
| `rxChannels` | table |  |  | yes | RX channels (receive coils), in the order of the C dimension of /rx/data. |
| `staticChannels` | table |  |  | no | Channels that drive a current constant within a frame (gradient or offset coils). |
| `auxChannels` | table |  |  | no | Auxiliary instruments: robot, temperature, current monitors, cameras, reference sensors. |
| `fieldSystems` | group |  |  | yes | Field system of each receive mode, named by the mode. |
| `transferFunctions` | group |  |  | no | Measured, frequency-dependent transfer functions the field systems refer to, so that the file holds everything needed to interpret the data. Named by the file name the configuration gives them (without directories, e.g. calibRX.h5). |

### Table `/setup/txChannels`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `id` | `string` | [R] | yes |  |
| `source` | `int64` | [R] | yes | Source of the channel in its field system. |
| `maxCurrent_A` | `float64` | [R] | no, default Inf | Largest allowed peak current. |

### Table `/setup/rxChannels`

One dataset per column, all with the same number of rows R (the last dimension); R is the dimension `C`.

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `id` | `string` | [R] | yes |  |

### Table `/setup/staticChannels`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `id` | `string` | [R] | yes |  |
| `type` | one of (or other): `dc`, `gradient` | [R] | yes |  |
| `source` | `int64` | [R] | yes |  |
| `maxCurrent_A` | `float64` | [R] | no, default Inf |  |

### Table `/setup/auxChannels`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `id` | `string` | [R] | yes |  |
| `quantity` | one of (or other): `position`, `pose`, `temperature`, `current`, `dac`, `field`, `image` | [R] | yes |  |
| `unit` | `string` | [R] | yes | Unit of the values (SI symbol). |
| `source` | `string` | [R] | no, default empty | Instrument or DAQ input. |
| `txChannel` | `string` | [R] | no, default empty | For a TX current monitor: the TX channel it measures. |

## `/setup/daq`

The data acquisition.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `baseFrequency_Hz` | dataset | `float64` | scalar | yes | Clock of the DAQ; the sampling frequency is this divided by the decimation. |
| `decimation` | dataset | `int64` | scalar | yes | Default decimation of the setup. |
| `decimations` | dataset | `int64` | [D] | no | Decimations the DAQ allows (none listed: any). |
| `discardAtFrameEnd` | dataset | `int64` | scalar | no, default `0` | Samples the DAQ drops at the end of each frame. |
| `channelMap` | table |  |  | no | DAQ input of each RX channel, where it is not the channel's position. |

### Table `/setup/daq/channelMap`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `daqChannel` | `int64` | [R] | yes |  |
| `rxChannel` | `string` | [R] | yes |  |

## `/setup/fieldSystems`

Field system of each receive mode, named by the mode.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{receiveMode}` | dataset | `toml` | scalar | yes | Coils, their positions, receive weights and transfer functions, as MagneticFieldConfigurator's field system file. In the file, `tfPath` of a sampled transfer function is the name of its group in /setup/transferFunctions. |

## `/setup/transferFunctions`

Measured, frequency-dependent transfer functions the field systems refer to, so that the file holds
everything needed to interpret the data. Named by the file name the configuration gives them (without
directories, e.g. calibRX.h5).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{name}` | group |  |  | yes | One sampled transfer function: a complex value per channel and frequency, interpolated linearly. |

## `/setup/transferFunctions/{name}`

One sampled transfer function: a complex value per channel and frequency, interpolated linearly.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@role` | attribute | one of (or other): `rx`, `tx`, `feedthrough` | scalar | yes | Receive path, transmit path, or TX→RX feedthrough. |
| `@unit` | attribute | `string` | scalar | no, default empty | Unit of the amplitude (output per input of the path, e.g. V/A). |
| `@measured` | attribute | `datetime` | scalar | no | When the transfer function was measured. |
| `@source` | attribute | `string` | scalar | no, default empty | How it was obtained (procedure, instrument, file). |
| `frequencies_Hz` | dataset | `float64` | [NFq] | yes |  |
| `amplitude` | dataset | `float64` | [CH, NFq] | yes |  |
| `phase_rad` | dataset | `float64` | [CH, NFq] | yes |  |

## `/scene`

The sensors in the setup.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `environment` | dataset | `toml` | scalar | no | Conditions of the measurement (phantom, medium, temperature set point …), free-form. |
| `sensors` | group |  |  | yes | One group per sensor placed in the setup, named by its id. |

## `/scene/sensors`

One group per sensor placed in the setup, named by its id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{sensor}` | group |  |  | yes | A built sensor: its design, the parameters of its modes, and its pose. |

## `/scene/sensors/{sensor}`

A built sensor: its design, the parameters of its modes, and its pose.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@serial` | attribute | `string` | scalar | no, default empty |  |
| `@notes` | attribute | `string` | scalar | no, default empty |  |
| `calibration` | dataset | `toml` | scalar | no | Calibration record of the sensor, free-form. |
| `parameters` | table |  |  | yes | Parameters of the modes, one row per (mode, parameter, source). Parameters: fNat_Hz (natural frequency), Q (small-amplitude quality factor), c (magnetic share of the stiffness), k_per_unit2 (quadratic damping coefficient, only with the quadratic damping law). A parameter may have several rows of different source, e.g. in a simulation the true value (simulation) and the value an algorithm is to assume (calibration). |
| `dampingLaw` | table |  |  | no | Damping law of each mode; modes not listed are damped linearly. |
| `design` | group |  |  | yes | The sensor's design: moving bodies, fixed magnets and modes, in the sensor frame. |
| `pose` | group |  |  | yes | Known pose of the sensor frame in the setup frame: fixed (one pose, no times_s), a trajectory (one pose per time in times_s), or unknown (none known). A guess and a region may be given in any case, as prior knowledge for estimation. |
| `motion` | group |  |  | no | Motion of the modes over time, named by mode (simulations). |

### Table `/scene/sensors/{sensor}/parameters`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `mode` | `string` | [R] | yes |  |
| `name` | one of (or other): `fNat_Hz`, `Q`, `c`, `k_per_unit2` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |
| `uncertainty` | `float64` | [R] | no, default NaN | Standard uncertainty; NaN if unknown. |
| `fixed` | `bool` | [R] | no, default `false` | Not to be estimated. |
| `source` | one of (or other): `calibration`, `datasheet`, `design`, `simulation`, `estimate` | [R] | no, default `"calibration"` | Where the value comes from; empty if unknown. |

### Table `/scene/sensors/{sensor}/dampingLaw`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `mode` | `string` | [R] | yes |  |
| `law` | one of: `linear`, `quadratic` | [R] | yes |  |

## `/scene/sensors/{sensor}/design`

The sensor's design: moving bodies, fixed magnets and modes, in the sensor frame.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@id` | attribute | `string` | scalar | yes |  |
| `@name` | attribute | `string` | scalar | no, default empty |  |
| `@version` | attribute | `string` | scalar | no, default empty |  |
| `bodies` | group |  |  | yes | Moving bodies, named by id. |
| `fixed` | group |  |  | no | Magnets fixed to the sensor housing, named by id (same nodes as a body's magnet, plus its pose). |
| `modes` | group |  |  | yes | Oscillation modes of the design, named by id. A sensor may have several modes and several bodies. |

## `/scene/sensors/{sensor}/design/bodies`

Moving bodies, named by id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{body}` | group |  |  | yes | A rigid moving body: either a magnet (shape and remanence) or a given moment and inertia. |

## `/scene/sensors/{sensor}/design/bodies/{body}`

A rigid moving body: either a magnet (shape and remanence) or a given moment and inertia.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `position_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` | Origin of the body in the sensor frame. |
| `u` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` | First axis of the body frame in the sensor frame. |
| `v` | dataset | `float64` | [3] | no, default `[0.0, 1.0, 0.0]` | Second axis of the body frame in the sensor frame. |
| `magnet` | group |  |  | no | The body's magnet; without it, moment_Am2 and inertia_kgm2 are given. |
| `moment_Am2` | dataset | `float64` | [3] | no | Magnetic moment in the body frame (bodies without a magnet). |
| `inertia_kgm2` | dataset | `float64` | [3, 3] | no | Inertia tensor about the body origin (bodies without a magnet). |
| `extraInertia_kgm2` | dataset | `float64` | [3, 3] | no | Inertia in addition to the magnet's (holder, glue). |

## `/scene/sensors/{sensor}/design/bodies/{body}/magnet`

The body's magnet; without it, moment_Am2 and inertia_kgm2 are given.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@shape` | attribute | one of: `sphere`, `cylinder`, `cube`, `ring` | scalar | yes |  |
| `diameter_m` | dataset | `float64` | scalar | no | Sphere, cylinder. |
| `height_m` | dataset | `float64` | scalar | no | Cylinder, ring. |
| `edge_m` | dataset | `float64` | scalar | no | Cube. |
| `outerDiameter_m` | dataset | `float64` | scalar | no | Ring. |
| `innerDiameter_m` | dataset | `float64` | scalar | no | Ring. |
| `Br_T` | dataset | `float64` | scalar | yes | Remanence. |
| `direction` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` | Direction of magnetisation in the body frame (unit vector). |
| `mass_kg` | dataset | `float64` | scalar | yes |  |

## `/scene/sensors/{sensor}/design/fixed`

Magnets fixed to the sensor housing, named by id (same nodes as a body's magnet, plus its pose).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{magnet}` | group |  |  | yes |  |

## `/scene/sensors/{sensor}/design/fixed/{magnet}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@shape` | attribute | one of: `sphere`, `cylinder`, `cube`, `ring` | scalar | yes |  |
| `diameter_m` | dataset | `float64` | scalar | no |  |
| `height_m` | dataset | `float64` | scalar | no |  |
| `edge_m` | dataset | `float64` | scalar | no |  |
| `outerDiameter_m` | dataset | `float64` | scalar | no |  |
| `innerDiameter_m` | dataset | `float64` | scalar | no |  |
| `Br_T` | dataset | `float64` | scalar | yes |  |
| `direction` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` |  |
| `mass_kg` | dataset | `float64` | scalar | yes |  |
| `position_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` |  |
| `u` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` |  |
| `v` | dataset | `float64` | [3] | no, default `[0.0, 1.0, 0.0]` |  |

## `/scene/sensors/{sensor}/design/modes`

Oscillation modes of the design, named by id. A sensor may have several modes and several bodies.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{mode}` | group |  |  | yes |  |

## `/scene/sensors/{sensor}/design/modes/{mode}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@type` | attribute | one of: `torsion`, `tilt`, `pendulum`, `bending`, `coupled`, `unknown` | scalar | yes |  |
| `@unit` | attribute | one of: `rad`, `m` | scalar | no, default `"rad"` | Unit of the modal coordinate. |
| `fNat_Hz` | dataset | `float64` | scalar | no | Nominal natural frequency of the design (the instance's value is in its parameters). |
| `shape` | table |  |  | yes | Mode shape: how each moving body moves per unit of the modal coordinate. |

### Table `/scene/sensors/{sensor}/design/modes/{mode}/shape`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `body` | `string` | [R] | yes |  |
| `axis` | `float64` | [3, R] | no, default `[0.0, 0.0, 0.0]` | Rotation axis (body frame); its length scales the rotation. |
| `scale` | `float64` | [R] | no, default `1.0` |  |
| `translation_m` | `float64` | [3, R] | no, default `[0.0, 0.0, 0.0]` |  |

## `/scene/sensors/{sensor}/pose`

Known pose of the sensor frame in the setup frame: fixed (one pose, no times_s), a trajectory (one pose
per time in times_s), or unknown (none known). A guess and a region may be given in any case, as prior
knowledge for estimation.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@kind` | attribute | one of: `fixed`, `trajectory`, `unknown` | scalar | yes |  |
| `@source` | attribute | one of (or other): `simulation`, `robot`, `manual`, `design`, `estimate` | scalar | no, default `"manual"` | Where the known pose comes from. |
| `times_s` | dataset | `float64` | [T] | no | Trajectory: time of each pose. |
| `position_m` | dataset | `float64` | [3, T] | no | Origin of the sensor frame (fixed or trajectory). |
| `u` | dataset | `float64` | [3, T] | no |  |
| `v` | dataset | `float64` | [3, T] | no |  |
| `positionUncertainty_m` | dataset | `float64` | [T] | no | Standard uncertainty of the position, per coordinate. |
| `angleUncertainty_rad` | dataset | `float64` | [T] | no | Standard uncertainty of the orientation, as an angle. |
| `guess` | group |  |  | no | Start value for estimating the pose. |
| `region` | dataset | `toml` | scalar | no | Region the pose is known to lie in, free-form. |

## `/scene/sensors/{sensor}/pose/guess`

Start value for estimating the pose.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `position_m` | dataset | `float64` | [3] | yes |  |
| `u` | dataset | `float64` | [3] | yes |  |
| `v` | dataset | `float64` | [3] | yes |  |

## `/scene/sensors/{sensor}/motion`

Motion of the modes over time, named by mode (simulations).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{mode}` | group |  |  | yes |  |

## `/scene/sensors/{sensor}/motion/{mode}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@source` | attribute | one of (or other): `simulation` | scalar | no, default `"simulation"` |  |
| `times_s` | dataset | `float64` | [TM] | yes |  |
| `phi` | dataset | `float64` | [TM] | yes | Modal coordinate, in the unit of the mode (rad or m). |
| `phiDot` | dataset | `float64` | [TM] | yes | Its rate, per second. |

## `/sequence`

The plan as it was written (level 1). Frames follow the pattern cyclically up to numFrames. A frame
consists of segments; in each, the TX channels drive or not and the receiver records, blanks or is off.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@name` | attribute | `string` | scalar | no, default empty |  |
| `numFrames` | dataset | `int64` | scalar | yes |  |
| `pattern` | dataset | `string` | [P] | yes | Frame type of each frame, repeated cyclically. |
| `receiveMode` | dataset | `string` | scalar | yes | Field system of the setup used (a key of /setup/fieldSystems). |
| `decimation` | dataset | `int64` | scalar | yes | Decimation of the DAQ clock used (resolved; never 0). |
| `frameTypes` | group |  |  | yes | Kinds of frames, named by id. |
| `tx` | table |  |  | no | The TX program: the waveform of each (channel, frame type, segment) that is not off. Waveforms are rows of /tx/waveforms; sensorTones waveforms are resolved in /tx/commanded. |
| `static` | group |  |  | no | Programs of the static channels, named by channel. |
| `control` | group |  |  | no | Closed-loop control: the controller's targets and start settings. |

### Table `/sequence/tx`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `channel` | `string` | [R] | yes |  |
| `frameType` | `string` | [R] | yes |  |
| `segment` | `int64` | [R] | yes |  |
| `waveform` | `int64` | [R] | yes | Row of /tx/waveforms. |

## `/sequence/frameTypes`

Kinds of frames, named by id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{frameType}` | group |  |  | yes |  |

## `/sequence/frameTypes/{frameType}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@purpose` | attribute | one of (or other): `general`, `tracking`, `sensing`, `calibration` | scalar | no, default `"general"` | What processing uses the frame for. |
| `segments` | table |  |  | yes | Segments of the frame in time order. |

### Table `/sequence/frameTypes/{frameType}/segments`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `samples` | `int64` | [R] | yes | Length in samples at the sampling frequency. |
| `tx` | `bool` | [R] | yes | The TX channels drive. |
| `rx` | one of: `record`, `blank`, `off` | [R] | yes | record: stored and valid; blank: stored, invalid (e.g. receiver blanked during TX); off: not stored. |

## `/sequence/static`

Programs of the static channels, named by channel.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{channel}` | group |  |  | yes |  |

## `/sequence/static/{channel}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `current_A` | dataset | `float64` | [K] | yes | Current per frame (one value: the same for all frames). |

## `/sequence/control`

Closed-loop control: the controller's targets and start settings.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `actuators` | dataset | `string` | [A] | no | TX channels the controller may change (none: every TX channel with a tone). |
| `weighting` | dataset | one of (or other): `maxNorm`, `minPower`, `clipped` | scalar | no, default `"maxNorm"` |  |
| `targets` | table |  |  | no | Quantities held at a set point, per (sensor, mode). |
| `controller` | dataset | `toml` | scalar | no | Settings of the controller (law, gains, search band …), free-form. |

### Table `/sequence/control/targets`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `sensor` | `string` | [R] | yes |  |
| `mode` | `string` | [R] | yes |  |
| `quantity` | one of (or other): `rxAmplitude`, `phiMax`, `phiMaxReference`, `phiMaxTracking` | [R] | yes |  |
| `setpoint` | `float64` | [R] | yes | In the unit of the quantity: V (rxAmplitude) or rad. |

## `/tx`

Level 2: what the TX and static channels were commanded to send. A row of /tx/commanded holds from sample
`sample` of its segment in its frame on, until a later row for the same (channel, frameType, segment); the
rows at frame 0 state the start. The waveform of a segment not listed is off.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `waveforms` | table |  |  | yes | Waveforms, referenced by row from /sequence/tx and /tx/commanded. kind = off: no output; tones: the sum of the tones firstTone … firstTone + numTones − 1 of /tx/tones; chirp: a linear sweep from f0_Hz to f1_Hz over the segment; samples: numSamples values from firstSample on in /tx/samples_A at the sampling frequency; sensorTones (plan only): one tone per measured sensor at its natural frequency, current_A in total. |
| `tones` | table |  |  | no | Tones of the tones waveforms: current_A · sin(2π f_Hz t + phase_rad), t from the segment start. |
| `samples_A` | dataset | `float64` | [Q] | no | Current samples of all samples waveforms, one after the other. |
| `commanded` | table |  |  | yes | Commanded waveforms over the measurement, one row per change. |
| `static` | table |  |  | no | Commanded currents of the static channels, one row per change (same rule as /tx/commanded). |
| `controlState` | table |  |  | no | State of the controller behind its changes, one row per (time, quantity): estimated amplitude, phase error, controller output … The names and their units are the controller's (unit in the name). |

### Table `/tx/waveforms`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `kind` | one of: `off`, `tones`, `chirp`, `samples`, `sensorTones` | [R] | yes |  |
| `current_A` | `float64` | [R] | no, default NaN | Peak current (chirp, sensorTones). |
| `f0_Hz` | `float64` | [R] | no, default NaN |  |
| `f1_Hz` | `float64` | [R] | no, default NaN |  |
| `phase_rad` | `float64` | [R] | no, default `0.0` |  |
| `firstTone` | `int64` | [R] | no, default `0` |  |
| `numTones` | `int64` | [R] | no, default `0` |  |
| `firstSample` | `int64` | [R] | no, default `0` |  |
| `numSamples` | `int64` | [R] | no, default `0` |  |

### Table `/tx/tones`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `f_Hz` | `float64` | [R] | yes |  |
| `current_A` | `float64` | [R] | yes |  |
| `phase_rad` | `float64` | [R] | no, default `0.0` |  |

### Table `/tx/commanded`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `frame` | `int64` | [R] | yes | First frame the row applies to. |
| `sample` | `int64` | [R] | no, default `0` | Sample within the segment from which the row applies in that frame (0: the whole segment). |
| `time_s` | `float64` | [R] | yes | When it was issued. |
| `channel` | `string` | [R] | yes |  |
| `frameType` | `string` | [R] | yes |  |
| `segment` | `int64` | [R] | yes |  |
| `waveform` | `int64` | [R] | yes | Row of /tx/waveforms (never sensorTones). |
| `cause` | one of (or other): `sequence`, `sensorTones`, `control`, `operator` | [R] | yes | Why: the plan, the resolution of sensor tones, the controller, or a manual change. |

### Table `/tx/static`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `frame` | `int64` | [R] | yes |  |
| `sample` | `int64` | [R] | no, default `0` | Sample within the frame from which the current applies (0: the whole frame). |
| `channel` | `string` | [R] | yes |  |
| `current_A` | `float64` | [R] | yes |  |
| `cause` | one of (or other): `sequence`, `control`, `operator` | [R] | yes |  |

### Table `/tx/controlState`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `time_s` | `float64` | [R] | yes |  |
| `frame` | `int64` | [R] | yes |  |
| `channel` | `string` | [R] | no, default empty |  |
| `sensor` | `string` | [R] | no, default empty |  |
| `mode` | `string` | [R] | no, default empty |  |
| `name` | `string` | [R] | yes |  |
| `value` | `float64` | [R] | yes |  |

## `/rx`

Level 3: what was measured, and when.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `samplingFrequency_Hz` | dataset | `float64` | scalar | yes | baseFrequency_Hz / decimation of the setup and sequence; given for readers. |
| `data` | group |  |  | yes | Receive samples, one array per frame type. |
| `dataScale_V` | dataset | `float64` | [C] | no | Volts at the DAQ input per stored unit of /rx/data, per RX channel; absent: 1 (float32 data only). |
| `dataOffset_V` | dataset | `float64` | [C] | no | Volts at the DAQ input of a stored zero, per RX channel; absent: 0. |
| `monitor` | group |  |  | no | TX currents recorded with the receive data (current monitors on DAQ inputs), one array per frame type. |
| `monitorChannels` | dataset | `string` | [M] | no | Auxiliary channels (of /setup/auxChannels) of the M dimension of /rx/monitor. |
| `monitorScale` | dataset | `float64` | [M] | no | Unit of the auxiliary channel per stored unit of /rx/monitor; absent: 1 (float32 data only). |
| `monitorOffset` | dataset | `float64` | [M] | no | Absent: 0. |
| `frames` | table |  |  | yes | Every recorded frame in time order. Planned frames without a row were lost. |

### Table `/rx/frames`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `frame` | `int64` | [R] | yes | Index of the frame in the sequence. |
| `frameType` | `string` | [R] | yes |  |
| `row` | `int64` | [R] | yes | Index along F in /rx/data/{frameType}. |
| `start_s` | `float64` | [R] | yes | Start of the frame on the measurement clock, as measured. |

## `/rx/data`

Receive samples, one array per frame type.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{frameType}` | dataset | `float32` or `int16` | [S, C, F] | yes | Stored samples (recorded and blanked segments, in segment order), per RX channel (order of /setup/rxChannels) and recorded frame of this type (order of /rx/frames). The voltage at the DAQ input is value × dataScale_V + dataOffset_V of the channel: float32 values are volts (scale 1, offset 0), int16 values are the DAQ's raw counts, stored without loss at half the size. The receive chain from the coil to the DAQ input (gain, frequency response) is the receive transfer function of the field system. |

## `/rx/monitor`

TX currents recorded with the receive data (current monitors on DAQ inputs), one array per frame type.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{frameType}` | dataset | `float32` or `int16` | [SM, M, FM] | yes | Samples aligned with /rx/data/{frameType}; value × monitorScale + monitorOffset is in the unit of the auxiliary channel (e.g. A). |

## `/aux`

Readings of auxiliary instruments, one group per channel of /setup/auxChannels.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{channel}` | group |  |  | yes | Either times_s for each value, or start_s and interval_s for regular sampling. |

## `/aux/{channel}`

Either times_s for each value, or start_s and interval_s for regular sampling.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `times_s` | dataset | `float64` | [N] | no |  |
| `start_s` | dataset | `float64` | scalar | no |  |
| `interval_s` | dataset | `float64` | scalar | no |  |
| `values` | dataset | `float64` | [V, N] | yes | In the unit of the channel (/setup/auxChannels). |
| `uncertainty` | dataset | `float64` | [V, N] | no | Standard uncertainty of each value. |

## `/provenance`

Software and configuration that produced the file.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `julia` | dataset | `string` | scalar | no, default empty |  |
| `host` | dataset | `string` | scalar | no, default empty |  |
| `setup` | dataset | `string` | scalar | no, default empty | Setup id and version. |
| `configHash` | dataset | `string` | scalar | no, default empty | Hash of the configuration files used. |
| `packages` | table |  |  | no |  |

### Table `/provenance/packages`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `name` | `string` | [R] | yes |  |
| `version` | `string` | [R] | yes | Version or git commit. |

