# 1 Overview

The MMR Data Format stores measurements with magneto-mechanical resonators (MMRs) and related wireless
magnetic sensors: LC circuits (with or without a quartz or piezo element) and magnetoelastic strips. All of
them are passive resonators. A setup of coils excites them with an alternating magnetic field, and receive
coils or magnetometers pick up the field they radiate while they ring. From the received signals one estimates where a sensor
is (tracking) and what it measures (sensing: its resonance frequency and damping change with pressure,
temperature, viscosity …).

The format is meant to let someone who did not take a measurement use it: to run their own tracking or
sensing algorithm on it, to compare algorithms on the same data, or to simulate a setup and compare with
reality. A file therefore holds not only the received samples but everything needed to interpret them: the
geometry of the coils, the transfer functions of the transmit and receive chains, what was sent, when each
frame was taken, and what is known about the sensors.

![A measurement and what the file keeps of it. The coils excite the sensor, which rings down; the
measurement file holds the setup, the sensors, the plan, the commands and the received samples, and results
of algorithms go to a results file.](figures/overview.svg)

## 1.1 File types

| File type | Format | Extension | Content |
|---|---|---|---|
| Measurement | `mmr-measurement` | `.mmr` | One measurement: setup, sensors, plan, commanded transmission, received data, timing |
| Results | `mmr-results` | `.mmr` | What algorithms estimated from measurements, with their configuration |
| Field system | `mmr-fieldsystem` | `.mmr` | Coils, magnets and magnetometers, their placement, channels and responses; also embedded in every measurement |

Every file has the extension `.mmr`; what kind it is says its root attribute `format`. A measurement is written
once and never changed. Results go to a file of their own (in a plain folder `run1.results.mmr` next to
`run1.mmr`), which names the measurement by its id and can grow as further algorithms are run. A result may build
on an earlier one (tracking first, then sensing with the tracked poses). Each file has an id of its own, by which
dataset stores and catalogues find it.

The field system has a file type of its own because a setup is described once and used by many
measurements, simulations and programs. A measurement embeds the field system it was taken with
(`/setup/fieldSystems`, chapter 5), so it stays complete on its own.

## 1.2 Sensor profiles

What every resonant sensor has is part of the measurement format: modes with a natural frequency and a
quality factor, a pose, a damping law. How a sensor is built differs by type. This part, the sensor's
*design*, follows a **sensor profile**, a schema of its own:

| Profile | Sensors | Design |
|---|---|---|
| `mmr` | Magneto-mechanical resonators, torsional and cantilever | Moving bodies with magnets, fixed magnets, mode shapes |
| `lc` | Resonant circuits (LC; LCQ with a quartz or piezo) | Coil, nominal L, C, R, further resonant elements |
| `magnetoelastic` | Magnetostrictive strips | Strips and their material, bias magnets or bias field, mode shapes |

A file may hold sensors of different profiles. A reader that does not know a profile still reads the rest of
the file and the common part of every sensor (chapter 4).

## 1.3 Three levels of a measurement

A measurement file separates what was planned, what was commanded and what was measured. They differ
whenever the measurement adapted itself while it ran:

1. **Planned** (`/sequence`): the sequence as written, with its frame types, the order of frames and the
   transmit program.
2. **Commanded** (`/tx`): what each transmit channel was told to send, frame by frame. It differs from the
   plan where a controller changed amplitudes, phases or frequencies, where an operator intervened, or where
   a tone "at the sensor's frequency" was resolved to a number.
3. **Measured** (`/rx`, `/aux`, `/events`): the received samples, transmit currents where a monitor exists,
   readings of other instruments, and the actual start time of every frame. A frame that was lost has no
   row.

An algorithm that wants to know what excited the sensor reads level 2; one that wants to reproduce the
measurement reads level 1.

## 1.4 Self-describing files

Every file is HDF5. Its root carries the attributes `format` and `version`, and the dataset `/schema` holds
the text of the schema it was written with. A schema lists every node of a file type: its path, element type,
shape, whether it is required, its default and its meaning (appendix A). Files that mount other schemas
(sensor profiles, the embedded field system) carry their text as well, under `/subschemas`. A file can
therefore be checked and documented without the program that wrote it, and without this specification at
hand.

The readers in this repository (Python `mmrdataformat`, Julia `MMRDataFormat`) read a file into nested
dictionaries and arrays, check it against its embedded schema and fill in defaults; they need only an HDF5
library.

## 1.5 Versions

Format versions are independent of the versions of any program. A version `0.3.x` only adds optional nodes
with defaults and values of open enumerations, so a reader of 0.3 reads every 0.3.x file. A change of the
minor version (0.4) may restructure. Each schema, including each sensor profile and the field system, has its
own version. A published data set names the format versions it follows (chapter 7).
