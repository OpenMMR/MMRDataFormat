# 3 The measurement file

A measurement file (`.mmr`, format `mmr-measurement` 0.2) has these top-level groups:

| Group | Content | Level |
|---|---|---|
| `/measurement` | Identity: id, start time, notes | |
| `/setup` | The hardware: channels, DAQ, field systems (field systems) | |
| `/scene` | The sensors: modes, parameters, design, pose | |
| `/sequence` | The plan: frame types, pattern, transmit program, control targets | planned |
| `/tx` | What the transmit and static channels were commanded to send | commanded |
| `/rx` | Received samples, monitored currents, timing of the frames | measured |
| `/aux` | Readings of auxiliary instruments | measured |
| `/events` | Things that happened during the measurement | measured |
| `/provenance` | Software and configuration that wrote the file | |

Besides these, the root holds `@format`, `@version`, `/schema` and, where schemas are mounted,
`/subschemas` (section 1.4).

This chapter walks through them using the example `examples/torsion-array4.mmr`: a simulated 2 × 2 array of
square coils that both transmit and receive, one torsional MMR 3 cm above it, and 19 frames in which all four
coils send a 113 Hz tone for 10 ms and then receive for 40 ms. The node-by-node reference is
[mmr-measurement-0.2](../schema/mmr-measurement-0.2.md).

## 3.1 `/measurement`: identity

`id` is a UUID (a UUIDv7 recommended) that results use to refer to the measurement. `start` is the start of the measurement
clock in UTC; every time in the file counts from it. `operator`, `notes` and `system` (the name of the
configuration the measurement was taken with) are free text and may be empty. A measurement whose samples
were derived from another one (transmit samples removed, downsampled, filtered) names it in `derivedFrom` and says
what was done in `derivation` (chapter 6.7).

## 3.2 `/setup`: the hardware

`/setup` describes the hardware as it was configured for the measurement; `@id`, `@name` and `@version`
identify the setup.

**Channels.** Three tables list the channels by id:

- `txChannels` (id, `source`, `maxCurrent_A`): the transmit channels. `source` is the transmit channel of the
  field system that the channel drives (the row of `/tx/channels` in the field system).
- `rxChannels` (id): the receive channels, in the order of the C dimension of the received data.
- `staticChannels` (id, `type`, `source`, `maxCurrent_A`), optional: channels with a current constant within
  a frame, of type `dc` or `gradient`; `source` as for the transmit channels.
- `auxChannels` (id, `quantity`, `unit`, `source`, `txChannel`), optional: other instruments. A current
  monitor names the transmit channel it measures in `txChannel`.

In the example there are four transmit channels `tx1` … `tx4` with sources 1 … 4 and four receive channels
`rx1` … `rx4`.

**DAQ.** `/setup/daq` gives the clock (`baseFrequency_Hz`), the default decimation, the decimations the DAQ
allows, and how many samples it drops at the end of each frame. The sampling frequency of a measurement is
the base frequency divided by the decimation of the sequence (example: 125 MHz / 2500 = 50 kHz). An optional
`channelMap` assigns DAQ inputs to receive channels where they differ from the channel's position.

**Field systems.** `/setup/fieldSystems/{receiveMode}` holds one field system per way the setup can be wired
(section 2.1); the sequence names the one it used. Each is a complete field system in the format `mmr-fieldsystem`
(chapter 5): the coils, magnets and magnetometers and where they are, which of them each transmit and receive channel drives or reads with
which weight, the transmit response (DAQ output voltage per ampere) and receive response (DAQ input voltage per
channel voltage) over frequency, and the direct coupling between transmit and receive channels. Together with
`txChannels` and `rxChannels` it states, for every received sample, which coils or magnetometers it came from and how volts
at the DAQ relate to the field there. In the example the field system is called `plain`.

## 3.3 `/scene`: the sensors

`/scene/sensors/{sensor}` holds one group per sensor in the setup, with what is known about it:

- `modes/{mode}`: the sensor's modes, each with `@type` (torsion, tilt, pendulum, bending, longitudinal,
  electrical …), `@unit` of its modal coordinate (rad, m, C) and optionally the nominal `fNat_Hz` of the
  design.
- `parameters`: a table of mode parameters, one row per (mode, name, source): value, standard uncertainty,
  whether it is to be held fixed in estimation, and where it comes from (calibration, datasheet, design,
  simulation, estimate). Every sensor has `fNat_Hz` and `Q`; profiles add names. A parameter may appear with
  several sources: in a simulation the true value and the value an algorithm is to assume.
- `dampingLaw`: per mode linear (the default) or quadratic.
- `design`: how the sensor is built, defined by its profile (`@profile`, `@profileVersion`).
- `pose`: the known pose (fixed, a trajectory with `times_s`, or unknown) with its source and uncertainty,
  optionally a start value (`guess`) and a region for estimation.
- `motion/{mode}`: in simulations, the modal coordinate and its rate over time.
- `calibration`: a free-form calibration record.

`/scene/environment` describes the conditions of the measurement (phantom, medium, temperature) in free form.

The example has one sensor `mmr` with profile `mmr`: one mode `torsion` (unit rad) with `fNat_Hz` = 113,
`Q` = 400 and `c` = 1, and a fixed pose at (10, 6, 30) mm. Chapter 4 describes sensors and their profiles in
detail.

What `/scene` holds is the knowledge about the sensors, not an instruction to an algorithm. Whether a tracking
algorithm may use the known pose, or only be judged against it, is for the algorithm to decide and record in its result.

## 3.4 `/sequence`: the plan

`/sequence` is the sequence as it was written.

- `numFrames` frames were planned. The `pattern` gives the frame type of each frame and is repeated
  cyclically (example: 19 frames, pattern `f`, one frame type).
- `receiveMode` names the field system used; `decimation` is the decimation actually used.
- `frameTypes/{frameType}` describes each frame type: its `@purpose` (general, tracking, sensing, calibration)
  and its `segments`, a table of (`samples`, `tx`, `rx`). In the example frame type `f` has three segments:
  500 samples transmitting with the receiver off, 50 samples silent with the receiver off, and 2000 samples
  recording, 51 ms in all at 50 kHz.
- `tx` is the transmit program: for each (channel, frame type, segment) that is not off, the row of
  `/tx/waveforms` it sends. In the example all four channels send waveform 0 in segment 0.
- `static/{channel}/current_A` gives the current of a static channel, one value or one per frame.
- `control`, optional, states closed-loop control: which transmit channels a controller may change
  (`actuators`), how it weights them (`weighting`: maxNorm, minPower, clipped), which quantity it holds at
  which set point per (sensor, mode) (`targets`: rxAmplitude, phiMax, …), and its own settings in free form
  (`controller`).

A waveform of kind `sensorTones` belongs to the plan only: "a tone at the natural frequency of each sensor
measured". It is resolved to concrete tones when the measurement starts, and those appear at level 2.

## 3.5 `/tx`: what was commanded

**Waveforms.** `/tx/waveforms` is a table of waveforms referenced by row from `/sequence/tx` and
`/tx/commanded`:

| `kind` | Signal | Columns used |
|---|---|---|
| `off` | no output | |
| `tones` | sum of tones `firstTone` … `firstTone + numTones − 1` of `/tx/tones` | `firstTone`, `numTones` |
| `chirp` | linear sweep from `f0_Hz` to `f1_Hz` over the segment, peak `current_A` | `f0_Hz`, `f1_Hz`, `current_A`, `phase_rad` |
| `samples` | `numSamples` currents from `firstSample` on in `/tx/samples_A`, at the sampling frequency | `firstSample`, `numSamples` |
| `sensorTones` | plan only (see above) | `current_A` |
| `unknown` | something was sent whose shape was not recorded (converted data) | `f0_Hz` where known |

A tone of `/tx/tones` is current_A · sin(2π f_Hz t + phase_rad) with t from the start of the segment. All
waveforms are given as **channel currents**; the transmit response of the field system converts them to DAQ
voltages. In the example waveform 0 is one tone of 0.3 A at 113 Hz.

**Commanded waveforms.** `/tx/commanded` records, one row per change, which waveform each (channel,
frame type, segment) was commanded to send: from frame `frame` (and from sample `sample` within the segment
in that frame) on, until a later row for the same (channel, frame type, segment). The rows at frame 0 state
the start; a segment without any row is off. Each row records when the command was issued (`time_s`) and why
(`cause`: sequence, sensorTones, control, operator). To find what channel c sent in segment s of frame n,
take the last row for (c, type of n, s) with `frame` ≤ n.

In the example the four rows at frame 0 with cause `sequence` say that all channels send waveform 0 in
segment 0, unchanged for the whole measurement. A controller that adjusts the amplitude every frame would add
a row per channel and frame with a new waveform and cause `control`.

`/tx/static` records the currents of the static channels in the same way. `/tx/controlState`, optional, holds
what the controller estimated and decided, one row per (time, quantity), with names and units chosen by the
controller.

## 3.6 `/rx`: what was measured

**Received samples.** `/rx/data/{frameType}` holds the samples of every recorded frame of that type, shape
[S, C, F]: samples, receive channels (order of `rxChannels`), frames (order of `/rx/frames`). S counts the
samples of the segments that record or blank, in segment order; segments that are off are not stored. In the
example `/rx/data/f` has shape [2000, 4, 19] (NumPy: (19, 4, 2000)).

The values are the voltage at the DAQ input. Either they are float32 volts, or int16 raw counts of the DAQ;
then the voltage is value × `dataScale_V` + `dataOffset_V` of the channel. int16 stores the counts without
loss at half the size. Data converted from a source that does not state its unit have `dataScale_V` NaN: the
values are proportional to the voltage, with an unknown scale. The chain from the coil or magnetometer to the DAQ input is the receive response of the field system.

**Monitored currents.** Where current monitors record the transmit currents with the receive data,
`/rx/monitor/{frameType}` holds them in the same layout, with the auxiliary channels in `monitorChannels`
and their own scale and offset.

**Frames.** `/rx/frames` lists every recorded frame in time order: its index in the sequence (`frame`), its
type, its row along F in `/rx/data/{frameType}`, and when it started (`start_s`), as measured; NaN if the start
was not recorded (data converted from such sources). A planned frame without a row was lost. The time of stored sample k of a frame is `start_s` plus the start of the segment the
sample lies in plus its position within that segment, divided by the sampling frequency where counted in
samples. In the example frame 0 starts at 0.765 s; the recording segment begins 550 samples (11 ms) after the
frame start, so sample k of `/rx/data/f` in frame 0 was taken at 0.765 s + (550 + k) / 50 kHz.

![One frame of the example (not to scale). Only the recording segment is stored; the time of a stored
sample counts from the measured start of its frame.](figures/frame.svg)

## 3.7 `/aux` and `/events`

`/aux/{channel}` holds the readings of an auxiliary instrument of `/setup/auxChannels`: `values` of shape
[V, N] (V components per reading, 1 for a scalar), either with `times_s` per reading or with `start_s` and
`interval_s` for regular sampling, optionally with `uncertainty`. Raw readings stay here in the instrument's
own frame and units; what follows from them for the sensors (a pose in the setup frame) is in `/scene`.

`/events` is a table of things that happened: a trigger, a lost frame, control switched on or off, a mark set
by the operator, each with its time, the frame concerned (−1 if none) and free-form details.

## 3.8 `/provenance`

Which software wrote the file and with which configuration: the program and its version (`software`), the host,
the setup, a hash of the configuration files, and a table of package names and versions. Readers do not need it to interpret the
data.

## 3.9 Reading the example

Python:

```python
import mmrdataformat as mdf

f = mdf.read("examples/torsion-array4.mmr")
data = mdf.get(f.tree, "/rx/data/f")                    # NumPy (F, C, S) = (19, 4, 2000)
fs = mdf.get(f.tree, "/rx/samplingFrequency_Hz")        # 50000.0
frames = mdf.get(f.tree, "/rx/frames")
seg = mdf.get(f.tree, "/sequence/frameTypes/f/segments")
offset = seg["samples"][:2].sum()                       # 550 samples before the recording segment
t0 = frames["start_s"][0] + offset / fs                 # time of the first stored sample of frame 0
```

Julia:

```julia
using MMRDataFormat
r = readFile("examples/torsion-array4.mmr")
data = getpath(r.tree, "/rx/data/f")                    # [S, C, F] = 2000 × 4 × 19
tones = getpath(r.tree, "/tx/tones")                    # f_Hz = [113.0], current_A = [0.3]
```
