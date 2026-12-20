# 6 Results

What an algorithm estimates from a measurement goes into a results file (format `mmr-results` 0.3). Measurement
files are never changed after they were written. A results file has its own id (`/id`), holds any number of
results, and may hold results of several measurements (each result names its measurement). Like every file of the
format it has the extension `.mmr`; its kind is the root attribute `format`. In a plain folder the results of
`run1.mmr` are conventionally in `run1.results.mmr`; in a dataset store (chapter 6.7) they lie in the experiment's
`processed/` folder. The node-by-node reference is [mmr-results-0.3](../schema/mmr-results-0.3.md).

## 6.1 A result

`/results/{result}` is one run of an algorithm on (part of) a measurement, named by a UUID:

| Node | Content |
|---|---|
| `measurement` | Id of the measurement (`/measurement/id` of the measurement file) |
| `measurementHash` | Hash of the measurement file, if the producer computed one |
| `parent` | Result this one builds on, if any |
| `created` | When it was made (UTC) |
| `method` | Name of the algorithm |
| `configuration` | Its complete configuration, free-form: enough to run it again on the same data |
| `frames` | Frames of the measurement the result covers (indices in the sequence) |
| `provenance` | Software that produced it |

Results form chains through `parent`: a frequency estimate, tracking that uses it, and sensing that uses the
tracked poses are three results, each naming the one before.

Estimates are tables with one row per (sensor, mode, frame), (sensor, frame) or (sensor, quantity, frame).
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

A result states which knowledge it used in its configuration: whether tracking started from the known pose
in `/scene`, whether sensing assumed the calibrated frequency. An evaluation compares the estimates with what
`/scene` knows: estimated poses with the known pose, estimated frequencies with parameters of source
`simulation` or `calibration`. Neither file prescribes which knowledge is fair to use; that is part of the
benchmark an evaluation defines.

## 6.7 Derived measurements and dataset stores

Samples that are not as acquired (transmit samples removed, downsampled, filtered, averaged) are a measurement of
their own, with a new id: `/measurement/derivedFrom` names the measurement they come from and
`/measurement/derivation` says what was done. Results are not measurements and go to results files.

A dataset store keeps files in a tree of store, projects, studies and experiments (one recording each), with the
acquired files of an experiment in `raw/` and everything derived from them (derived measurements, results) in
`processed/`. Files are identified by the id inside them (`/measurement/id`, `/id`), not by their names, so
they can be named freely (e.g. by the time they were written) and copied out of the store without losing their
identity. The format does not depend on a store: every file is complete on its own.
