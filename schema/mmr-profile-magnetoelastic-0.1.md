# Sensor profile magnetoelastic: magnetostrictive resonators, version 0.1.0

Format `mmr-profile-magnetoelastic`, version 0.1.0, schema language `mmr-schema/1`. Generated from the schema; do not edit.

The design of a magnetoelastic resonance sensor: one or more strips of a magnetostrictive material that
vibrate along their length, magnetised by a bias field from magnets in the sensor or from outside. An
alternating field along a strip excites its longitudinal modes; the vibrating strip's magnetisation changes
with the strain and radiates the signal. The frequency depends on the bias field (ΔE effect), and a coating
can make it depend on what the strip is exposed to.

Mounted at /scene/sensors/{sensor}/design of a measurement file (@profile = "magnetoelastic"); paths here
are relative to it. The modes themselves are part of the measurement format: type longitudinal, unit m (the
displacement of the strip end). Parameter names this profile adds to the core's fNat_Hz and Q: dfdB_HzperT
(change of the natural frequency with the bias field along the strip) and biasField_T (the bias field along
the strip during the measurement).

## `/`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `strips` | group |  |  | yes | The strips, named by id. |
| `fixed` | group |  |  | no | Bias magnets fixed to the sensor housing, named by id (as in profile mmr). |
| `biasField_T` | dataset | `float64` | [3] | no | Bias field applied from outside the sensor (by the setup), in the sensor frame; absent if the bias magnets provide it. |
| `modeShapes` | group |  |  | yes | Mode shapes, named by the mode id. |

## `/strips`

The strips, named by id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{strip}` | group |  |  | yes | A rectangular strip; it vibrates along its length (u). |

## `/strips/{strip}`

A rectangular strip; it vibrates along its length (u).

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `length_m` | dataset | `float64` | scalar | yes | Length along u. |
| `width_m` | dataset | `float64` | scalar | yes | Width along v. |
| `thickness_m` | dataset | `float64` | scalar | yes |  |
| `position_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` | Centre of the strip in the sensor frame. |
| `u` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` | Length direction of the strip in the sensor frame (unit vector). |
| `v` | dataset | `float64` | [3] | no, default `[0.0, 1.0, 0.0]` | Width direction of the strip in the sensor frame (unit vector, orthogonal to u). |
| `material` | group |  |  | yes | The strip material; values a datasheet does not give are NaN. |
| `coating` | dataset | `toml` | scalar | no | A layer on the strip (sensing layer, protection): free-form description. |

## `/strips/{strip}/material`

The strip material; values a datasheet does not give are NaN.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `name` | dataset | `string` | scalar | no, default empty | Name of the alloy or product. |
| `youngsModulus_Pa` | dataset | `float64` | scalar | yes | Young's modulus at the bias point (it depends on the bias field). |
| `density_kgperm3` | dataset | `float64` | scalar | yes |  |
| `poissonRatio` | dataset | `float64` | scalar | no, default NaN |  |
| `saturationPolarization_T` | dataset | `float64` | scalar | no, default NaN | μ0 times the saturation magnetisation. |
| `saturationMagnetostriction` | dataset | `float64` | scalar | no, default NaN | Relative change of length at saturation (dimensionless). |

## `/fixed`

Bias magnets fixed to the sensor housing, named by id (as in profile mmr).

*Optional.*

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{magnet}` | group |  |  | yes |  |

## `/fixed/{magnet}`

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `@order` | attribute | `int64` | scalar | no | Position in the list (from 0); without it, the order of the names. |
| `@shape` | attribute | one of: `sphere`, `cylinder`, `cube`, `ring`, `cuboid` | scalar | yes | Form of the magnet; bias magnets are often thin strips (cuboid). |
| `diameter_m` | dataset | `float64` | scalar | no | Sphere, cylinder. |
| `height_m` | dataset | `float64` | scalar | no | Cylinder, ring. |
| `edge_m` | dataset | `float64` | scalar | no | Cube. |
| `outerDiameter_m` | dataset | `float64` | scalar | no | Ring. |
| `innerDiameter_m` | dataset | `float64` | scalar | no | Ring. |
| `dimensions_m` | dataset | `float64` | [3] | no | Cuboid: edge lengths along the magnet's u, v and u × v. |
| `Br_T` | dataset | `float64` | scalar | yes | Remanence. |
| `direction` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` | Direction of magnetisation in the magnet frame (unit vector). |
| `mass_kg` | dataset | `float64` | scalar | no, default NaN |  |
| `position_m` | dataset | `float64` | [3] | no, default `[0.0, 0.0, 0.0]` |  |
| `u` | dataset | `float64` | [3] | no, default `[1.0, 0.0, 0.0]` |  |
| `v` | dataset | `float64` | [3] | no, default `[0.0, 1.0, 0.0]` |  |

## `/modeShapes`

Mode shapes, named by the mode id.

| Name | Kind | Type | Shape | Required | Description |
|---|---|---|---|---|---|
| `{mode}` | table |  |  | yes | Shape of a mode of the sensor (/scene/sensors/{sensor}/modes/{mode}): which strips vibrate in it, in which longitudinal harmonic, and how far each strip end moves per unit of the modal coordinate. |

### Table `/modeShapes/{mode}`

One dataset per column, all with the same number of rows R (the last dimension).

| Column | Type | Shape | Required | Description |
|---|---|---|---|---|
| `strip` | `string` | [R] | yes |  |
| `harmonic` | `int64` | [R] | no, default `1` | 1: fundamental (half a wavelength over the length), n: the n-th longitudinal mode. |
| `scale` | `float64` | [R] | no, default `1.0` |  |

