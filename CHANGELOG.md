# Changelog

Format versions of the MMR Data Format. Package versions of the readers are independent.

## Measurement and results 0.2 (draft): version number

The draft is numbered 0.2, directly after the format of earlier software (0.1); its content is the same. Files with
the version 0.3.0, written while the draft had that number, have to be converted.

## Field system 0.1 (draft): new name, magnetometers

- The format `mmr-coils` is now `mmr-fieldsystem`: everything in a setup that generates or measures magnetic fields. The
  tables `/tx/coils` and `/rx/coils` are `/tx/wiring` and `/rx/wiring`.
- Part type `magnetometer`: one sensitive axis of an instrument that measures the field (fluxgate, Hall, optically
  pumped, SQUID, …), as receiver: component or magnitude, sensitivity, offset, response over frequency, sensing volume,
  range and noise. Sensitivity and offset measured on an instance are columns of `/placements`.
- Readers: `readFieldSystem` and `fieldSystemSchema` in Julia (were `readCoils`, `coilSchema`), the module `fieldsystem`
  with `read_fieldsystem` and `magnetometer_output` in Python (was `coils`).

## Coils 0.1 (draft): inner corner radius

- `/parts/{part}/outline/innerCornerRadius_m` (optional): corner radius at the inner edge of a rectangular winding
  pack; the layers' radii go linearly from `cornerRadius_m` to it. Without it the radius shrinks with the outline.

## Results 0.2 (draft): results, one extension, file ids

- Results instead of processings: the format `mmr-results` (was `mmr-processing`), with `/results/{result}`
  (was `/processings/{processing}`) and a file id `/id`. A results file may hold results of several measurements.
- One extension `.mmr` for every file of the format (measurements, results, coil systems); the kind is the root
  attribute `format`. Plain folders: `<name>.results.mmr` next to `<name>.mmr`; coil system files get an optional
  `/id`.
- Derived measurements: `/measurement/derivedFrom` and `/measurement/derivation` for samples that are not as
  acquired.
- Dataset stores (chapter 6.7): files are identified by the ids inside them, not by their names.

## Measurement 0.2 (draft): what a source does not state

For data converted from sources that do not describe everything: `/rx/dataScale_V` may be NaN (values
proportional to the voltage, scale unknown), `start_s` of `/rx/frames` may be NaN (start not recorded), and the
waveform kind `unknown` marks a transmission whose shape was not recorded.

## HDF5 only

All file types are HDF5; coil systems are no longer stored as TOML (`.coils.h5` instead of `.coils.toml`), and
the sensor design examples are measurements (`lc-array4.mmr`, `magnetoelastic-array4.mmr`). Free-form nodes of
type toml (TOML text inside a file) stay.

## Measurement 0.2 (draft): all indices from 0

`source` of `/setup/txChannels` and `/setup/staticChannels` (the row of `/tx/channels` in the field system)
counts from 0 like every other index in the file, and so does `daqChannel` of `/setup/daq/channelMap`; both
counted from 1 before.

## Sensor profiles lc 0.1 and magnetoelastic 0.1 (draft)

`lc`: a resonant circuit, its coil described as a coil part of `mmr-coils` (outline, winding pack, optional
ferrite core) placed in the sensor frame; nominal inductance, capacitance and loss resistance; optional further
elements (quartz, piezo) as Butterworth–Van Dyke equivalent circuits in series or parallel. `magnetoelastic`:
magnetostrictive strips (size, pose, material, optional coating), bias magnets or an external bias field, mode
shapes as (strip, longitudinal harmonic, scale). Measurement 0.2: mode type `longitudinal` added to the open list.

## Coil system 0.1 (draft)

Parts described once and placed many times; coils as outline, winding pack and optional bending; magpylib's
primitives for everything else; channels as weighted sums of placements; couplings. Stored in HDF5.
Transmit and receive responses state their kind: constant, measured or (transmit only) model, a voltage
amplifier driving the channel's resistance and inductance. The transmit response is the only drive calibration
(no separate `drive_VperA`).

## Measurement and processing 0.2 (draft)

Sensors have a common core (modes with type, unit and nominal frequency; parameters; damping law; reference
pose; simulated motion) and a design defined by a sensor profile: `/scene/sensors/{sensor}/design` is a
profile mount point. Profile `mmr` 0.1 (schema `mmr-profile-mmr-0.1`) holds the design of magneto-mechanical
resonators, torsional and cantilever: moving bodies, fixed magnets, mode shapes. Mode types and units are open
lists (adds `electrical` and `C`). Schema language: `profile = true` on a group; `embed = "<format>-<major.minor>"`
mounts a fixed schema; files carry the schemas they mount under `/subschemas`. Field systems
(`/setup/fieldSystems/{receiveMode}`) are coil systems (`mmr-coils` 0.1, embedded) with their transmit and
receive responses; `/setup/transferFunctions` is gone.

First format defined by a schema. Earlier files (written by earlier acquisition software) are called 0.1
(legacy) and 0.2; they are not described by a schema.
