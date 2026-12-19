# 5 Coil systems

A coil system (format `mmr-coils` 0.1) describes the coils and other field sources of a setup, how they are
wired into transmit and receive channels, and what is known about their electrical behaviour. It is what is
needed to compute the field a transmit channel produces at a point, and the voltage a moving sensor induces in
a receive channel. The same tree is stored as a file of its own (`.coils.toml`, or HDF5) and inside every
measurement under `/setup/fieldSystems/{receiveMode}`. The node-by-node reference is
[mmr-coils-0.1](../schema/mmr-coils-0.1.md); the examples are `examples/array4.coils.toml` (the coil system of
`torsion-array4.mmr`) and `examples/saddle.coils.toml`.

The description has four parts: parts (what each kind of coil or magnet is), placements (where each instance
is), channels (how instances are wired), and couplings (what acts between them).

## 5.1 Frame

A coil system has one global, right-handed frame, the setup frame of the measurements that use it. `frame`
says in words where its origin and axes are ("centre of the array plane, z towards the sample"). An optional
`workingVolume` gives the box in which sensors are expected.

## 5.2 Parts

`parts/{part}` lists each distinct physical part once, named by its id: a coil design used eight times in
an array is one part. Its `type` says what it is:

| `type` | Description | Nodes |
|---|---|---|
| `coil` | An outline with a winding pack, optionally bent | `outline`, `winding`, `bendRadius_m` |
| `circle` | One circular loop in the x-y plane | `diameter_m`, `turns` |
| `polyline` | A conductor along points | `vertices_m`, `turns` |
| `cuboidMagnet` | A homogeneously polarised cuboid | `dimensions_m`, `polarization_T` |
| `cylinderMagnet` | A homogeneously polarised cylinder along z | `diameter_m`, `height_m`, `polarization_T` |
| `dipole` | A magnetic moment | `moment_Am2` |
| `uniformField` | A field proportional to the current, equal everywhere | `field_TperA` |
| `gradientField` | A field proportional to the current, growing linearly from the origin | `gradient_TperAm` |

Every part is given in its own frame. A **coil** is the usual case:

- `outline` is the outer contour of the winding pack in the part's x-y plane: a circle (`diameter_m`) or a
  rectangle (`size_m` = [a, b], a along x, b along y, with an optional `cornerRadius_m`; b/2 gives a racetrack).
- `winding` is the pack: `turns`, its radial `width_m` inwards from the outline, its `height_m` along z
  (centred on z = 0), and `layers` = [n_radial, n_axial]. The turns are spread evenly over the layers. Layer
  (i, j), counted from 1, is the outline shrunk by (i − ½)·width/n_radial, at height
  (j − ½)·height/n_axial − height/2, and carries turns/(n_radial·n_axial) ampere-turns per ampere. A flat spiral
  is height 0 with layers [turns, 1]; a thin coil is width and height 0 with layers [1, 1].
- `bendRadius_m`, for rectangles: side b is bent onto a cylinder parallel to x (saddle coils). b becomes the
  arc length; a point (x, y, z) of the flat layer goes to (x, ρ sin(y/ρ), z − ρ(1 − cos(y/ρ))) with ρ the bending
  radius. 0 is flat.

The coil's axis is its z axis; a positive current gives a positive field along +z at the coil centre.

![A coil part and its placement. Left: outline and winding pack in the part's own frame (z out of the page).
Middle: the pack in cross-section with layers [3, 2]. Right: a placement puts the part into the global frame by
its position, its axis (the part's z) and its x.](figures/coil-part.svg)

Every part expands into current loops (circles and polylines) and magnets as in the Python library magpylib.
This expansion defines the field; a reader may compute it in any other way that agrees with it.
`mmrdataformat.coils` in this repository does it with magpylib.

`nominal` holds the nominal electrical values of a part (resistance, self-inductance), with their source
(computed or datasheet). `hints` holds non-normative hints for programs (display colour, discretisation);
readers may ignore them.

## 5.3 Placements

The table `placements` has one row per physical instance of a part: its id (`name`), the `part`, its origin
`position_m`, its z axis `axis` and its x axis `x` in the global frame. The rotation from part to global
coordinates is R = [x, axis × x, axis]. Values measured on this instance go here as well: resistance,
inductance with the frequency it was measured at, and the date. NaN means not measured; then the part's
nominal value applies.

In `array4.coils.toml`, one part (a 25 mm square coil of 20 turns) is placed four times at (±13.5, ±13.5, 0)
mm. In `saddle.coils.toml`, one saddle part is placed twice, at x = ±0.15 m with opposite axes.

## 5.4 Channels

**Transmit.** `tx/channels` lists the transmit channels in order, with the largest peak current each may
carry. `tx/coils` says which placements a channel drives: one row per (channel, placement), the current in
the placement being `factor` times the channel current. A pair of coils in anti-series is one channel with
factors 1 and −1.

**Receive.** `rx/channels` lists the receive channels in order. `rx/coils` says which placements a channel
sums: the channel voltage is the sum of `factor` times the voltage induced in each placement.

![From part to channel in `array4.coils.toml`: one part, placed four times, one transmit channel per placement;
a measurement refers to the channels by their row.](figures/coil-chain.svg)

A measurement refers to these channels from `/setup/txChannels` and `/setup/staticChannels` (column `source`:
the row of `tx/channels`, counted from 0)
and `/setup/rxChannels` (same order as `rx/channels`).

## 5.5 Responses

Responses state how the electronics between the DAQ and the coils behave over frequency. All are complex,
stored as real and imaginary parts, with the phasor convention x(t) = Re(X e^{iωt}).

**Transmit response** `tx/responses/{channel}`: the DAQ output voltage needed per ampere of channel current,
in V/A. A current I at frequency f needs the DAQ output voltage H(f)·I; the commanded currents of a
measurement (section 3.5) are converted with it. A channel without a response is driven with H = 1 V/A; either
all channels have a response or none.

**Receive response** `rx/responses/{channel}`: the voltage at the DAQ input per voltage induced in the
channel, in V/V. The received samples of a measurement (section 3.6) divided by it are the coil voltages.

Each response has a `kind`:

| `kind` | Given as | Transmit | Receive |
|---|---|---|---|
| `constant` | one complex value (`re`, `im` with one entry), the same at all frequencies | yes | yes |
| `measured` | values over frequency (`f_Hz`, `re`, `im`) | yes | yes |
| `model` | a voltage amplifier of gain G driving the channel's resistance R and inductance L: H(f) = (R + 2πi f L)/G | yes | no |

A measured response is interpolated linearly in its complex value between the given frequencies and held at
the nearest end value outside them. The model needs no measurement and already gives the phase lag of an
inductive load; a measured response is more accurate where one exists.

`saddle.coils.toml` uses the model for its two transmit channels (R = 2 Ω, L = 1.5 mH, G = 20 and R = 1.5 Ω,
L = 0.8 mH, G = 20) and a measured receive response at three frequencies.

## 5.6 Couplings

`couplings` holds quantities between placements or channels:

- `mutualInductance_H`: the mutual inductances between placements, a symmetric P × P matrix with the
  self-inductances on its diagonal, computed or measured.
- `feedthrough`: the measured direct coupling from transmit into receive channels without a sensor, as the
  voltage at the receive coil terminals per transmit current over frequency, shape [RX, TX, NF].
- `feedthrough_H`: the same as mutual inductances between receive and transmit channels (u = −M dI/dt), used
  where no measured feedthrough exists.

Feedthrough matters where the receiver records while the transmitter drives, or where the transmit current
has not fully decayed when recording starts.

## 5.7 TOML and HDF5

The same tree is stored in either form. In TOML, groups are tables and datasets are keys; a table node may be
written as an array of inline tables, one per row (as the placements in the examples), and readers turn it into
columns. Nested lists are in Julia order: the innermost list runs over the first dimension, so `vertices_m` of
shape [3, NV] is a list of [x, y, z] points. In HDF5, and inside a measurement, the tree is stored as groups and
datasets like the rest of the file.
