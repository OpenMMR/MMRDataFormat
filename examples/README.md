# Examples

| File | Content |
|---|---|
| `torsion-array4.mmr` | Simulated: a 2 × 2 array of 25 mm square coils that transmit and receive, one torsion MMR (113 Hz, Q 400) 3 cm above it; 10 ms tone at 113 Hz, then 40 ms receive at 50 kHz; 19 recorded frames. Written by MMRBase (MMR.jl) with the simulator of MMRPhysics. |
| `array4.coils.toml` | The coil system of `torsion-array4.mmr` in the coil format. |
| `lc-quartz.design.toml` | Invented: the design of an LCQ sensor (profile `lc`): a 10 mm coil with a ferrite core, a capacitor tuning the circuit to 32.76 kHz, a quartz in series. The `design` subtree of a sensor, as TOML. |
| `magnetoelastic-strip.design.toml` | Invented: the design of a magnetoelastic sensor (profile `magnetoelastic`): a 30 mm strip (fundamental near 76 kHz) with a coating and a bias magnet strip. The `design` subtree of a sensor, as TOML. |
| `saddle.coils.toml` | Invented: a saddle pair with layered winding packs, a Helmholtz pair, a permanent magnet, a measured resistance and a receive response. |
