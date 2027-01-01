# Examples

| File | Content |
|---|---|
| `torsion-array4.mmr` | Simulated: a 2 × 2 array of 25 mm square coils that transmit and receive, one torsion MMR (113 Hz, Q 400) 3 cm above it; 10 ms tone at 113 Hz, then 40 ms receive at 50 kHz; 19 recorded frames. |
| `lc-array4.mmr` | Synthetic: the same array with an invented LCQ sensor (profile `lc`): a 10 mm coil on a ferrite core, a capacitor tuning the circuit to 32.76 kHz, a quartz in series; 1 ms tone at the quartz frequency, then 8 ms receive at 250 kHz; 10 frames. |
| `magnetoelastic-array4.mmr` | Synthetic: the same array with an invented magnetoelastic strip (profile `magnetoelastic`): 30 mm long, fundamental near 76 kHz, a coating and a bias magnet strip; 1 ms tone at the fundamental, then 8 ms receive at 250 kHz; 10 frames. |
| `array4-fieldsystem.mmr` | The field system of the three measurements as a file of its own. |
| `saddle-fieldsystem.mmr` | Invented: a saddle pair with layered winding packs, a Helmholtz pair, a permanent magnet, a measured resistance and a receive response. |
| `magnetometer-fieldsystem.mmr` | Invented: a drive loop, two three-axis fluxgates with a response over frequency (one axis pair also as a gradiometer) and a scalar optically pumped magnetometer. |

The received signals of the synthetic measurements are damped sinusoids at the sensor's modes plus noise, not a
field simulation. `generate.jl` writes every file here except `torsion-array4.mmr`:
`julia --project=julia examples/generate.jl`.
