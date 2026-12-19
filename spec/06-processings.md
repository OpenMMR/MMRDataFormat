# 6 Processings

What an algorithm estimates from a measurement goes into a companion file, `<name>.processings.h5` next to
`<name>.mmr` (format `mmr-processing` 0.3). The measurement file itself is never changed after it was
written. A companion file holds any number of processings and grows as further algorithms are run. The
node-by-node reference is [mmr-processing-0.3](../schema/mmr-processing-0.3.md).

## 6.1 A processing

`/processings/{processing}` is one run of an algorithm on (part of) a measurement, named by a UUID:

| Node | Content |
|---|---|
| `measurement` | Id of the measurement (`/measurement/id` of the measurement file) |
| `measurementHash` | Hash of the measurement file, if the producer computed one |
| `parent` | Processing this one builds on, if any |
| `created` | When it was made (UTC) |
| `method` | Name of the algorithm |
| `configuration` | Its complete configuration, free-form: enough to run it again on the same data |
| `frames` | Frames of the measurement that were processed (indices in the sequence) |
| `provenance` | Software that produced it |

Processings form chains through `parent`: a frequency estimate, tracking that uses it, and sensing that uses
the tracked poses are three processings, each naming the one before.

Results are tables with one row per (sensor, mode, frame), (sensor, frame) or (sensor, quantity, frame).
Times (`time_s`) are on the measurement clock and state the instant an estimate refers to. `flags` is a list of
names separated by commas, empty if none (`lowSNR`, `notConverged`, `outsideBand` …).

## 6.2 Mode estimates

`modes/estimates` has one row per (sensor, mode, frame): the natural frequency `fNat_Hz`, the instantaneous
frequency `fInst_Hz` (large amplitudes of some sensors lower it), the decay rate `lambda_per_s` of the
amplitude, the `amplitude` of the modal coordinate in the unit of the mode, and the 3 × 3 covariance of
(fNat_Hz, lambda_per_s, amplitude). Values not estimated are NaN. The quality factor follows as
Q = π fNat_Hz / lambda_per_s.

`modes/projections`, optional, holds per estimate the amplitude of each component of the signal in each
receive channel: the per-channel signature that tracking fits a pose to.

## 6.3 Pose estimates

`poses/estimates` has one row per (sensor, frame): the pose of the sensor frame in the setup frame
(`position_m`, `u`, `v`, as in `/scene`), and optionally its 6 × 6 covariance of position (m) and rotation
vector (rad) in the tangent space.

## 6.4 Measurands

`sensing`, optional, has one row per (sensor, quantity, frame): a quantity derived from the modes
(temperature, pressure, viscosity …) with its value, its SI unit, and its standard uncertainty.

## 6.5 Further values

What an algorithm produces beyond the fixed columns goes into a table `extra` next to the estimates
(`modes/extra`, `poses/extra`), with one row per (row of the estimates, name, value). The unit is part of the
name, as everywhere (`psi0_rad`). This keeps the fixed columns comparable between algorithms
while each can store its own diagnostics.

## 6.6 Comparing with what is known

A processing states which knowledge it used in its configuration: whether tracking started from the known pose
in `/scene`, whether sensing assumed the calibrated frequency. An evaluation compares the estimates with what
`/scene` knows: estimated poses with the known pose, estimated frequencies with parameters of source
`simulation` or `calibration`. Neither file prescribes which knowledge is fair to use; that is part of the
benchmark an evaluation defines.
