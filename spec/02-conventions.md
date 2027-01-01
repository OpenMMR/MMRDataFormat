# 2 Terms and conventions

## 2.1 Terms

**Channel.** A transmit (TX) channel is a current source driving one or more coils; a receive (RX) channel is
one voltage recorded by the data acquisition (DAQ), from one or more coils or magnetometers. Which of them belong to a channel,
and with which weights, is part of the field system. Static channels drive a current that is constant within a
frame (offset or gradient coils). Auxiliary channels are other instruments: a robot, a thermometer, a current
monitor.

**Frame.** The unit of a measurement. A frame is a fixed time span in which the transmitter excites, then
the receiver records the sensor's response. Frames of the same
**frame type** have the same timing and the same transmit program (up to changes by a controller). A
sequence lists its frame types and the **pattern** in which they follow each other, repeated cyclically up
to the number of frames.

**Segment.** A frame consists of segments in time order. In each segment the transmit channels drive or are
silent, and the receiver records, blanks (stores samples that are not valid, for instance while the
transmitter drives) or is off (stores nothing). A typical pulsed frame has three segments: excitation,
a short gap, reception.

**Waveform.** What a transmit channel sends in one segment: off, a sum of tones, a linear chirp, or stored
samples.

**Mode.** A resonance of a sensor, with its natural frequency `fNat_Hz`, its quality factor `Q` and a
damping law. A sensor may have several modes (a torsion and a pendulum mode; an LC circuit and its quartz).
The state of a mode is a single **modal coordinate** (an angle, a displacement or a charge).

**Pose.** Position and orientation of a sensor's own frame in the setup frame.

**Receive mode.** A setup may be wired in several ways (for instance the same coils used to transmit and
receive, or separate receive coils). Each way is a **field system** of the setup, named by its receive mode;
a sequence uses one of them.

## 2.2 Coordinates

All positions are in the **setup frame**, the coordinate system in which the field system is given. A sensor
has its own **sensor frame**; its design (magnets, coil, strips) is given there, and its pose maps it into the
setup frame.

An orientation is given by two unit vectors **u** and **v**: the first two axes of the rotated frame,
expressed in the parent frame. The third axis is u × v. The same convention is used for sensor poses and for
parts inside a sensor. Coils and magnetometers in the field system are placed by their axis (their z axis) and their x axis.

## 2.3 Units and names

SI units throughout. The unit is part of a node's name, after an underscore: `f_Hz`, `start_s`,
`current_A`, `position_m`, `inertia_kgm2`, `field_TperA`. A name without a unit suffix is dimensionless (`Q`,
`turns`, `scale`) or states its unit elsewhere (columns `unit` of auxiliary channels, attribute `@unit` of a
mode). Angles are in radians.

## 2.4 Arrays and indices

Shapes in this specification are given in **Julia (column-major) order**, the first index running fastest.
C, NumPy and h5py see them reversed: received data of shape [S, C, F] (samples, channels, frames) is an
array of shape (F, C, S) in NumPy, so `data[f, c, :]` is one channel of one frame.

Dimensions are named by capital letters, and every node with the same dimension has the same length there:
the C of `/rx/data` is the number of rows of `/setup/rxChannels`. Some dimensions are bound per instance
(S and F per frame type), which the schema states.

Indices stored in the file (frames, rows, segments, waveforms, tones, channels of the field system) count
**from 0**, as rows in HDF5 and NumPy do. Julia readers add 1 where they index.

## 2.5 Time

Times are seconds on the **measurement clock**, which starts at `/measurement/start` (UTC). Frame start times,
the times at which commands were issued, readings of instruments and events all use this clock, so they can
be put side by side without conversion. Within a frame, samples are counted from the start of the frame or of
a segment at the sampling frequency, which is the DAQ's base frequency divided by the decimation.

## 2.6 Groups, tables and lists

Data are stored as HDF5 groups, datasets and attributes; attributes are written `@name` here.

A **table** is a group with one dataset per column, all with the same number of rows. Rows are the last
dimension in Julia order (the first axis in NumPy): a column of 3-vectors in a table of N rows has shape
[3, N]. Optional columns with a default may be left out.

A **list of named things** (frame types, sensors, modes, coil parts) is a group with one subgroup per element,
named by its id. Where the order matters, each element carries `@order` (counting from 0); without it the
order of the names applies.

## 2.7 Values

- Strings, including those of the types uuid, datetime and toml, are variable-length UTF-8.
- An **enumeration** lists the allowed values of a string. A closed enumeration is fixed for the format
  version; an **open** one may gain values in a patch version, and readers should accept values they do not
  know.
- **NaN** marks an unknown number where the schema says so (an uncertainty, a measured resistance); `inf`
  means "no limit" (a maximum current).
- A few nodes are **free-form**: TOML text whose content the format does not prescribe (a controller's
  settings, a sensor's calibration record, the conditions of a measurement). Readers return them as
  dictionaries.

## 2.8 Required, optional, unknown

A node is required unless the schema gives it a default or marks it optional. Readers fill in the default of
an absent optional node. Nodes the schema does not know are allowed: readers keep them and list them, and a
validator does not count them as errors. This lets a writer add data the format does not yet describe, at the
price that no other reader will interpret them.
