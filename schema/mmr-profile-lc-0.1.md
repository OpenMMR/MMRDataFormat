# Sensor profile lc: resonant circuits, version 0.1.0

Format `mmr-profile-lc`, version 0.1.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

The design of a wireless resonant circuit (LC sensor): a coil that couples to the field, a capacitor, the
losses of the circuit, and optionally further resonant elements in the circuit such as a quartz or a piezo
(LCQ). The coil is described as a coil part of a field system (mmr-fieldsystem): an outline with a winding pack,
placed in the sensor frame, so its field and its coupling to transmit and receive coils follow from the same
expansion as theirs.

Mounted at /scene/sensors/{sensor}/design of a measurement file (@profile = "lc"); paths here are relative
to it. The modes themselves are part of the measurement format: the circuit's mode has type electrical and
unit C (the charge on the capacitor); each further element may add a mode. Parameter names this profile
adds to the core's fNat_Hz and Q: L_H, C_F, R_Ohm (values of the instance, fitted or measured), and per
element mode the names of its equivalent circuit.

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `coil` | group |  |  | yes | The sensor coil: a coil part as in mmr-fieldsystem (type coil), with its pose in the sensor frame. |
| `circuit` | group |  |  | yes | Nominal values of the circuit (design or datasheet); the values of the instance are in the sensor's parameters. |
| `elements` | group |  |  | no | Further resonant elements in the circuit (LCQ), named by id. |

## `/coil`

The sensor coil: a coil part as in mmr-fieldsystem (type coil), with its pose in the sensor frame.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `outline` | group |  |  | yes | Outer outline of the winding pack in the coil's x-y plane. |
| `winding` | group |  |  | yes | The winding pack. |
| `bendRadius_m` | dataset | `float64` | scalar | no, default `0.0` | Rectangular outline: bending radius of side b; 0 is flat. |
| `position_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` | Origin of the coil frame in the sensor frame. |
| `axis` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 1.0]` | Coil z axis in the sensor frame, unit length. |
| `x` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` | Coil x axis in the sensor frame, unit length, orthogonal to axis. |
| `core` | group |  |  | no | A magnetic core in the coil (ferrite rod), along the coil axis and centred on the coil origin. |

## `/coil/outline`

Outer outline of the winding pack in the coil's x-y plane.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `shape` | dataset | one of: `circle`, `rectangle` | scalar | yes | Form of the outline. |
| `diameter_m` | dataset | `float64` | scalar | no, default NaN | circle: outer diameter. |
| `size_m` | dataset | `float64` | [2] | no, default NaN (all entries) | rectangle: outer side lengths a (along x) and b (along y). |
| `cornerRadius_m` | dataset | `float64` | scalar | no, default `0.0` | rectangle: outer corner radius. |

## `/coil/winding`

The winding pack.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `turns` | dataset | `float64` | scalar | yes | Number of turns. |
| `width_m` | dataset | `float64` | scalar | no, default `0.0` | Radial width of the pack, inwards from the outline. |
| `height_m` | dataset | `float64` | scalar | no, default `0.0` | Height of the pack along z, centred on z = 0. |
| `layers` | dataset | `int64` | [2] | no, default `[1, 1]` | Number of radial and axial layers the turns are distributed over. |

## `/coil/core`

A magnetic core in the coil (ferrite rod), along the coil axis and centred on the coil origin.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `diameter_m` | dataset | `float64` | scalar | yes |  |
| `length_m` | dataset | `float64` | scalar | yes |  |
| `relativePermeability` | dataset | `float64` | scalar | yes | Relative permeability of the core material. |
| `material` | dataset | `string` | scalar | no, default empty |  |

## `/circuit`

Nominal values of the circuit (design or datasheet); the values of the instance are in the sensor's parameters.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `inductance_H` | dataset | `float64` | scalar | yes | Inductance of the coil, with core. |
| `capacitance_F` | dataset | `float64` | scalar | yes |  |
| `resistance_Ohm` | dataset | `float64` | scalar | no, default NaN | Series loss resistance of the circuit; NaN: unknown. |

## `/elements`

Further resonant elements in the circuit (LCQ), named by id.

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{element}` | group |  |  | yes | An element described by its Butterworth–Van Dyke equivalent circuit: a motional branch (R, L, C in series) parallel to a shunt capacitance. |

## `/elements/{element}`

An element described by its Butterworth–Van Dyke equivalent circuit: a motional branch (R, L, C in series) parallel to a shunt capacitance.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@type` | attribute | one of (or other): `quartz`, `piezo` | scalar | yes | Kind of element. |
| `@connection` | attribute | one of: `series`, `parallel` | scalar | yes | How the element sits in the circuit: in series with the coil and capacitor, or parallel to the capacitor. |
| `@mode` | attribute | `string` | scalar | no, default empty | Id of the mode (/scene/sensors/{sensor}/modes) at the element's resonance; empty if none is listed. |
| `motionalResistance_Ohm` | dataset | `float64` | scalar | yes |  |
| `motionalInductance_H` | dataset | `float64` | scalar | yes |  |
| `motionalCapacitance_F` | dataset | `float64` | scalar | yes |  |
| `shuntCapacitance_F` | dataset | `float64` | scalar | no, default `0.0` |  |

