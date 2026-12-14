# Sensor profile mmr: magneto-mechanical resonators, version 0.1.0

Format `mmr-profile-mmr`, version 0.1.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

The design of a magneto-mechanical resonator (MMR): rigid moving bodies carrying magnets, magnets fixed to
the housing, and the shapes of the modes, all in the sensor frame. Covers torsional MMRs (mode type
torsion) and cantilever MMRs such as SMOL (mode type bending, shapes with translation and rotation).

Mounted at /scene/sensors/{sensor}/design of a measurement file (@profile = "mmr"); paths here are relative
to it. The modes themselves (type, unit, nominal frequency) and their parameters are part of the measurement
format; this profile adds the parameter names c (magnetic share of the stiffness) and k_per_unit2 (quadratic
damping coefficient, with the quadratic damping law).

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `bodies` | group |  |  | yes | Moving bodies, named by id. |
| `fixed` | group |  |  | no | Magnets fixed to the sensor housing, named by id (same nodes as a body's magnet, plus its pose). |
| `modeShapes` | group |  |  | yes | Mode shapes, named by the mode id. |

## `/bodies`

Moving bodies, named by id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{body}` | group |  |  | yes | A rigid moving body: either a magnet (shape and remanence) or a given moment and inertia. |

## `/bodies/{body}`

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

## `/bodies/{body}/magnet`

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

## `/fixed`

Magnets fixed to the sensor housing, named by id (same nodes as a body's magnet, plus its pose).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{magnet}` | group |  |  | yes |  |

## `/fixed/{magnet}`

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

## `/modeShapes`

Mode shapes, named by the mode id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{mode}` | table |  |  | yes | Shape of a mode of the sensor (/scene/sensors/{sensor}/modes/{mode}): how each moving body moves per unit of the modal coordinate. |

### Table `/modeShapes/{mode}`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `body` | `string` | [R] | yes |  |
| `axis` | `float64` | [3, R] | no, default `[0.0, 0.0, 0.0]` | Rotation axis (body frame); its length scales the rotation. |
| `scale` | `float64` | [R] | no, default `1.0` |  |
| `translation_m` | `float64` | [3, R] | no, default `[0.0, 0.0, 0.0]` |  |

