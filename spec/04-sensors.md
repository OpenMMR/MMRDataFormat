# 4 Sensors

All sensors the format describes are passive magnetic resonators: an excitation field drives one or more
resonances, and the sensor radiates a field while it rings. What all of them share, the modes and what is
known about them, is part of the measurement format and the same for every sensor (section 4.1). How a sensor
is built is described by its **design**, which follows a sensor profile (sections 4.2 to 4.5).

## 4.1 The common part

A sensor is a group `/scene/sensors/{sensor}`, named by its id, with `@serial` and `@notes`, and `@order` where
the order of several sensors matters.

**Modes.** `modes/{mode}` lists the resonances. Each has a type, the unit of its modal coordinate, and
optionally the nominal natural frequency of the design:

| `@type` | Oscillation | Typical `@unit` |
|---|---|---|
| `torsion`, `tilt` | rotation of a magnet about an axis | rad |
| `pendulum` | a magnet swinging on a suspension | rad |
| `bending` | a cantilever bending | m |
| `longitudinal` | a strip vibrating along its length | m |
| `electrical` | a resonant circuit | C |
| `coupled`, `unknown` | a mixed mode; a mode not yet identified | |

The list is open: a new kind of sensor may use a type not listed.

**Parameters.** The table `parameters` holds what is known about the modes of this sensor instance, one row
per (mode, name, source):

| Column | Meaning |
|---|---|
| `mode` | Id of the mode |
| `name` | `fNat_Hz` (natural frequency) and `Q` (quality factor at small amplitude) for every sensor; profiles add names |
| `value`, `uncertainty` | The value and its standard uncertainty (NaN: unknown) |
| `fixed` | `true`: an estimator is to hold it, not estimate it |
| `source` | `calibration`, `datasheet`, `design`, `simulation`, `estimate` |

A parameter may appear more than once with different sources. A simulated measurement, for instance, can
state the true natural frequency (source `simulation`) and the value an algorithm is to assume (source
`calibration`), and an evaluation compares the estimate with the first.

**Damping.** `dampingLaw` gives per mode a linear (the default) or quadratic damping law. The quadratic law
describes air damping of large mechanical amplitudes; its coefficient is a parameter of the profile.

**Pose.** `pose` gives the pose of the sensor frame in the setup frame, as far as it is known (section 3.3):
fixed, a trajectory, or unknown, with its source and uncertainty, plus a start value and a region for
estimation.

**Motion.** In simulations, `motion/{mode}` holds the modal coordinate `phi` and its rate `phiDot` over time:
the ground truth of the sensor's response.

**Design.** `design` is the sensor's design. Its attributes `@id`, `@name` and `@version` identify the design
(many sensors can share one), and `@profile` and `@profileVersion` name the profile its content follows.

## 4.2 Profiles

A sensor profile is a schema of its own (format `mmr-profile-<name>`, with its own version) whose paths are
relative to the `design` group. A file carries the text of every profile schema it uses under `/subschemas`.
A reader checks the design against it; a reader that does not know a profile keeps the design unchecked and
reports it, and still reads the common part. The profile also states which parameter names it adds and what
the modal coordinate of each of its mode types means.

Designs are given in the **sensor frame**. Orientations inside a design use the vectors u and v as everywhere
in the format (section 2.2).

| Profile | Version | Reference |
|---|---|---|
| `mmr` | 0.1 | [mmr-profile-mmr-0.1](../schema/mmr-profile-mmr-0.1.md) |
| `lc` | 0.1 | [mmr-profile-lc-0.1](../schema/mmr-profile-lc-0.1.md) |
| `magnetoelastic` | 0.1 | [mmr-profile-magnetoelastic-0.1](../schema/mmr-profile-magnetoelastic-0.1.md) |

## 4.3 Profile `mmr`: magneto-mechanical resonators

A magneto-mechanical resonator carries a permanent magnet on an elastic or magnetic restoring element. The
excitation field exerts a torque or force on the magnet; once excited, the magnet oscillates, and its moving
dipole field induces the signal in the receive coils. The profile covers torsional MMRs (a magnet rotating
about an axis, restored by a fibre or by the field of a second, fixed magnet) and cantilever MMRs (a magnet on
a beam).

![Profile `mmr`. Left: a torsional MMR, its rotor on a fibre above a fixed magnet; the torsion mode rotates the
rotor about the fibre. Right: a cantilever MMR; its bending mode moves and tilts the magnet at the tip.](figures/profile-mmr.svg)

The design has three parts:

- `bodies/{body}`: the rigid bodies that move. A body is either a magnet (`magnet`: shape sphere, cylinder, cube
  or ring with its dimensions, remanence `Br_T`, direction of magnetisation, mass) or given directly by its
  magnetic moment `moment_Am2` and inertia tensor `inertia_kgm2`. `extraInertia_kgm2` adds the inertia of a
  holder or glue. Each body has a pose in the sensor frame (`position_m`, `u`, `v`).
- `fixed/{magnet}`: magnets fixed to the housing, which shape the restoring field; same description as a
  body's magnet, with a pose.
- `modeShapes/{mode}`: for each mode, a table saying how each body moves per unit of the modal coordinate:
  a rotation about `axis` (in the body frame; its length scales the rotation), multiplied by `scale`, and a
  translation `translation_m`. A torsion mode rotates one body about one axis; a cantilever bending mode
  translates the magnet and tilts it at the same time.

Parameter names added by the profile: `c`, the magnetic share of the stiffness (the part of the restoring force
that comes from the field of the fixed magnets, which makes the frequency depend on external fields), and
`k_per_unit2`, the coefficient of quadratic damping.

In the example the sensor has one body `rotor`, given by its moment (0.0335 A m² along x) and its inertia,
and one mode `torsion` that rotates the rotor about its z axis.

## 4.4 Profile `lc`: resonant circuits

An LC sensor is a coil closed by a capacitor. The excitation field induces a current; the circuit rings at
$1/(2\pi\sqrt{LC})$, and the coil's field induces the signal. An LCQ sensor has a further resonant element in the
circuit, a quartz or a piezo, whose sharp resonance carries the measurement while the coil provides the
coupling.

![Profile `lc`. Left: an LCQ sensor, a coil on a ferrite core closed by a capacitor and a quartz in series. Right:
the Butterworth–Van Dyke circuit that describes the quartz.](figures/profile-lc.svg)

- `coil`: the sensor coil, described like a coil part of the coil format (chapter 5): an `outline` (circle or
  rectangle) with a `winding` pack (turns, width, height, layers), an optional bend, and a pose in the sensor
  frame (`position_m`, coil `axis`, `x`). An optional `core` (ferrite rod) gives its diameter, length and
  relative permeability. Because the coil uses the same description as the transmit and receive coils, its
  coupling to them follows from the same field computation.
- `circuit`: nominal inductance, capacitance and series loss resistance of the circuit.
- `elements/{element}`, optional: further resonant elements, each with `@type` (quartz, piezo, open list),
  `@connection` (in series with coil and capacitor, or parallel to the capacitor), the mode it produces
  (`@mode`), and its Butterworth–Van Dyke equivalent circuit: motional resistance, inductance and capacitance
  in series, parallel to a shunt capacitance.

The circuit's mode has type `electrical` and unit C (the charge on the capacitor); each element may add a
mode. Parameter names added by the profile: `L_H`, `C_F`, `R_Ohm` (values of the instance), and for element
modes the names of their equivalent circuit.

`examples/lc-array4.mmr` holds an invented LCQ sensor: a 10 mm coil of 40 turns on a ferrite core, 1 mH and
23.6 nF (32.76 kHz, Q 103), with a quartz in series (32.78 kHz, Q 46 000). Its two modes `circuit` and `quartz`
have type `electrical`; the received signals are synthetic (damped sinusoids at the two modes plus noise).

## 4.5 Profile `magnetoelastic`: magnetostrictive strips

A magnetoelastic sensor is a thin strip of a magnetostrictive alloy, magnetised by a bias field. An
alternating field along the strip makes it vibrate along its length; the vibration changes its magnetisation
(the inverse magnetostrictive effect), which radiates the signal. The fundamental frequency is roughly
$f_1 \approx \frac{1}{2L}\sqrt{E/(\rho(1-\nu^2))}$ for length L, Young's modulus E, density ρ and Poisson ratio ν. Since E depends on the
bias field (ΔE effect), so does the frequency; a coating that takes up mass or changes stiffness makes it
depend on the environment.

![Profile `magnetoelastic`, side view with the thickness exaggerated: a coated strip with a bias magnet above
it. In the fundamental the ends move in opposite directions about a node in the middle; below, the
displacement along the strip in the first two harmonics.](figures/profile-magnetoelastic.svg)

- `strips/{strip}`: one or more strips, each with length (along u), width (along v), thickness and pose, its
  `material` (name, Young's modulus at the bias point, density, Poisson ratio, saturation polarisation,
  saturation magnetostriction; values a datasheet does not give are NaN) and an optional free-form `coating`.
- `fixed/{magnet}`: bias magnets fixed to the sensor, described as in profile `mmr`, and additionally as a
  `cuboid` (bias magnets are often thin strips themselves).
- `biasField_T`: a bias field applied from outside (by the setup), where there is no bias magnet.
- `modeShapes/{mode}`: for each mode, which strips vibrate in it, in which longitudinal harmonic (1: the
  fundamental), and with which `scale` relative to the modal coordinate.

Modes have type `longitudinal` and unit m: the modal coordinate is the displacement of the strip end.
Parameter names added by the profile: `dfdB_HzperT` (change of the natural frequency with the bias field along
the strip) and `biasField_T` (the bias field along the strip during the measurement).

`examples/magnetoelastic-array4.mmr` holds an invented sensor: a 30 mm × 6 mm × 28 µm strip with a
fundamental near 76 kHz, a thin coating, and a bias magnet strip 1 mm above it; the received signals are
synthetic (a damped sinusoid at the fundamental plus noise).

## 4.6 Further sensor types

A sensor type that fits none of the profiles gets a profile of its own: a schema `mmr-profile-<name>` with its
own version, mounted at `design` like the others. The common part (modes, parameters, pose) needs no change,
since its lists of mode types, units and parameter names are open.
