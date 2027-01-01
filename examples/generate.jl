# Writes the example files that are not recordings: the field systems *-fieldsystem.mmr, and
# the synthetic measurements lc-array4.mmr and magnetoelastic-array4.mmr, which take the setup of
# torsion-array4.mmr and replace sensor, sequence and data.
#
#     julia --project=julia examples/generate.jl
#
# The received signals of the synthetic measurements are damped sinusoids at the sensor's modes plus noise,
# with an amplitude per receive channel that falls with the distance to the sensor; they are not a field
# simulation.
using MMRDataFormat, Random, UUIDs, Dates

const DIR = @__DIR__
dict(ps...) = Dict{String,Any}(ps...)

# ---------------------------------------------------------------------------------------------- field systems

array4 = dict(
  "frame" => "origin at the centre of the array plane, z towards the sensor",
  "name" => "2 x 2 array",
  "workingVolume" => dict("centre_m" => [0.0, 0.0, 0.03], "size_m" => [0.06, 0.06, 0.06]),
  "parts" => dict("square" => dict("type" => "coil",
    "outline" => dict("shape" => "rectangle", "size_m" => [0.025, 0.025]),
    "winding" => dict("turns" => 20.0))),
  "placements" => dict(
    "name" => ["c11", "c21", "c12", "c22"],
    "part" => fill("square", 4),
    "position_m" => [-0.0135 0.0135 -0.0135 0.0135; -0.0135 -0.0135 0.0135 0.0135; 0.0 0.0 0.0 0.0],
    "axis" => repeat([0.0, 0.0, 1.0], 1, 4),
    "x" => repeat([-1.0, 0.0, 0.0], 1, 4)),
  "tx" => dict(
    "channels" => dict("name" => ["tx1", "tx2", "tx3", "tx4"]),
    "wiring" => dict("channel" => ["tx1", "tx2", "tx3", "tx4"], "placement" => ["c11", "c21", "c12", "c22"])),
  "rx" => dict(
    "channels" => dict("name" => ["rx1", "rx2", "rx3", "rx4"]),
    "wiring" => dict("channel" => ["rx1", "rx2", "rx3", "rx4"], "placement" => ["c11", "c21", "c12", "c22"])))

saddle = dict(
  "frame" => "z along the bore, origin at its centre",
  "name" => "saddle and Helmholtz pairs",
  "workingVolume" => dict("centre_m" => [0.0, 0.0, 0.0], "size_m" => [0.12, 0.12, 0.12]),
  "parts" => dict(
    "saddle" => dict("type" => "coil",
      "outline" => dict("shape" => "rectangle", "size_m" => [0.12, 0.25]),
      "winding" => dict("width_m" => 0.01, "height_m" => 0.006, "layers" => [5, 2], "turns" => 30.0),
      "bendRadius_m" => 0.15,
      "nominal" => dict("resistance_Ohm" => 1.5, "source" => "computed")),
    "ring" => dict("type" => "coil",
      "outline" => dict("shape" => "circle", "diameter_m" => 0.3),
      "winding" => dict("width_m" => 0.005, "height_m" => 0.01, "layers" => [2, 4], "turns" => 24.0)),
    "magnet" => dict("type" => "cuboidMagnet", "dimensions_m" => [0.02, 0.02, 0.01],
      "polarization_T" => [0.0, 0.0, 1.3])),
  "placements" => dict(
    "name" => ["sx+", "sx-", "hz+", "hz-", "bias"],
    "part" => ["saddle", "saddle", "ring", "ring", "magnet"],
    "position_m" => [0.15 -0.15 0.0 0.0 0.0; 0.0 0.0 0.0 0.0 0.0; 0.0 0.0 0.075 -0.075 -0.3],
    "axis" => [1.0 -1.0 0.0 0.0 0.0; 0.0 0.0 0.0 0.0 0.0; 0.0 0.0 1.0 1.0 1.0],
    "x" => [0.0 0.0 1.0 1.0 1.0; 0.0 0.0 0.0 0.0 0.0; 1.0 1.0 0.0 0.0 0.0],
    "resistance_Ohm" => [1.62, NaN, NaN, NaN, NaN],
    "measuredOn" => ["2026-11-20", "", "", "", ""]),
  "tx" => dict(
    "channels" => dict("name" => ["x", "z"], "maxCurrent_A" => [8.0, 8.0]),
    "wiring" => dict("channel" => ["x", "x", "z", "z"], "placement" => ["sx+", "sx-", "hz+", "hz-"],
                    "factor" => [1.0, -1.0, 1.0, 1.0]),
    "responses" => dict(
      "x" => dict("kind" => "model", "resistance_Ohm" => 2.0, "inductance_H" => 1.5e-3, "gain_VperV" => 20.0),
      "z" => dict("kind" => "model", "resistance_Ohm" => 1.5, "inductance_H" => 0.8e-3, "gain_VperV" => 20.0))),
  "rx" => dict(
    "channels" => dict("name" => ["x"]),
    "wiring" => dict("channel" => ["x", "x"], "placement" => ["sx+", "sx-"], "factor" => [1.0, -1.0]),
    "responses" => dict("x" => dict("f_Hz" => [100.0, 1000.0, 10000.0], "re" => [10.0, 9.9, 8.1],
                                    "im" => [0.0, -0.6, -4.2], "unit" => "V/V"))))

# A drive loop, two three-axis fluxgates and a scalar magnetometer: every axis is a placement at its own element.
magnetometer = dict(
  "frame" => "origin at the centre of the drive loop, z along its axis towards the sensor",
  "name" => "drive loop with magnetometers",
  "workingVolume" => dict("centre_m" => [0.0, 0.0, 0.04], "size_m" => [0.06, 0.06, 0.06]),
  "parts" => dict(
    "loop" => dict("type" => "coil", "outline" => dict("shape" => "circle", "diameter_m" => 0.1),
      "winding" => dict("width_m" => 0.004, "height_m" => 0.01, "layers" => [4, 10], "turns" => 40.0)),
    "fluxgate" => dict("type" => "magnetometer", "magnetometer" => dict(
      "principle" => "fluxgate", "measures" => "component", "sensitivity_VperT" => 1.0e5, "range_T" => 1.0e-4,
      "noise_TperSqrtHz" => 1.0e-11, "bandwidth_Hz" => 3000.0, "size_m" => [0.001, 0.001, 0.02],
      "response" => dict("f_Hz" => [0.0, 1000.0, 3000.0], "re" => [1.0, 0.95, 0.5], "im" => [0.0, -0.22, -0.5]))),
    "opm" => dict("type" => "magnetometer", "magnetometer" => dict(
      "principle" => "opticallyPumped", "measures" => "magnitude", "sensitivity_VperT" => 1.0e6, "range_T" => 1.0e-4,
      "noise_TperSqrtHz" => 1.0e-12, "bandwidth_Hz" => 400.0, "size_m" => [0.004, 0.004, 0.004]))),
  "placements" => dict(
    "name" => ["loop", "fg1y", "fg1x", "fg1z", "fg2x", "fg2y", "fg2z", "opm1"],
    "part" => ["loop", fill("fluxgate", 6)..., "opm"],
    "position_m" => [0.0 0.08 0.08 0.08 -0.08 -0.08 -0.08 0.0; 0.0 0.0 -0.015 0.015 -0.015 0.0 0.015 0.12; zeros(1, 8)],
    "axis" => [0.0 0.0 1.0 0.0 1.0 0.0 0.0 0.0; 0.0 1.0 0.0 0.0 0.0 1.0 0.0 0.0; 1.0 0.0 0.0 1.0 0.0 0.0 1.0 1.0],
    "x" => [1.0 0.0 0.0 1.0 0.0 0.0 1.0 1.0; 0.0 0.0 1.0 0.0 1.0 0.0 0.0 0.0; 0.0 1.0 0.0 0.0 0.0 1.0 0.0 0.0],
    "sensitivity_VperT" => [NaN, NaN, 1.02e5, NaN, 1.02e5, NaN, NaN, NaN],
    "measuredOn" => ["", "", "2026-12-15", "", "2026-12-15", "", "", ""]),
  "tx" => dict(
    "channels" => dict("name" => ["drive"], "maxCurrent_A" => [2.0]),
    "wiring" => dict("channel" => ["drive"], "placement" => ["loop"])),
  "rx" => dict(
    "channels" => dict("name" => ["fg1x", "fg1y", "fg1z", "gradX", "opm"]),
    "wiring" => dict("channel" => ["fg1x", "fg1y", "fg1z", "gradX", "gradX", "opm"],
                     "placement" => ["fg1x", "fg1y", "fg1z", "fg1x", "fg2x", "opm1"],
                     "factor" => [1.0, 1.0, 1.0, 1.0, -1.0, 1.0])))

systemSchema = loadSchema(schemaPath("mmr-fieldsystem", "0.1"))
# a field-system file has an id of its own; the field systems embedded in the measurements below have none
fileId(name) = string(uuid5(UUID("3f2b9c1e-5a7d-4e6b-8c0f-1d2e3f4a5b6c"), name))
writeSchemaFile(joinpath(DIR, "array4-fieldsystem.mmr"), systemSchema, merge(array4, dict("id" => fileId("array4-fieldsystem"))))
writeSchemaFile(joinpath(DIR, "saddle-fieldsystem.mmr"), systemSchema, merge(saddle, dict("id" => fileId("saddle-fieldsystem"))))

writeSchemaFile(joinpath(DIR, "magnetometer-fieldsystem.mmr"), systemSchema, merge(magnetometer, dict("id" => fileId("magnetometer-fieldsystem"))))

# ------------------------------------------------------------------------------------------ sensor designs

lcDesign = dict(
  "@profile" => "lc", "@profileVersion" => "0.1", "@id" => "lcq-example", "@name" => "LCQ example",
  "@version" => "1",
  "coil" => dict(
    "outline" => dict("shape" => "circle", "diameter_m" => 0.010),
    "winding" => dict("turns" => 40.0, "width_m" => 0.0008, "height_m" => 0.002, "layers" => [4, 10]),
    "core" => dict("diameter_m" => 0.004, "length_m" => 0.008, "relativePermeability" => 20.0,
                   "material" => "ferrite (example)"),
    "position_m" => [0.0, 0.0, 0.0], "axis" => [0.0, 0.0, 1.0], "x" => [1.0, 0.0, 0.0]),
  "circuit" => dict("inductance_H" => 1.0e-3, "capacitance_F" => 23.6e-9, "resistance_Ohm" => 2.0),
  "elements" => dict("q1" => dict("@type" => "quartz", "@connection" => "series", "@mode" => "quartz",
    "motionalResistance_Ohm" => 35.0e3, "motionalInductance_H" => 7860.0, "motionalCapacitance_F" => 3.0e-15,
    "shuntCapacitance_F" => 1.5e-12)))

meDesign = dict(
  "@profile" => "magnetoelastic", "@profileVersion" => "0.1", "@id" => "me-example",
  "@name" => "Magnetoelastic strip example", "@version" => "1",
  "strips" => dict("s1" => dict(
    "length_m" => 0.030, "width_m" => 0.006, "thickness_m" => 28.0e-6,
    "position_m" => [0.0, 0.0, 0.0], "u" => [1.0, 0.0, 0.0], "v" => [0.0, 1.0, 0.0],
    "material" => dict("name" => "amorphous ribbon (example values)", "youngsModulus_Pa" => 1.5e11,
      "density_kgperm3" => 7900.0, "poissonRatio" => 0.3, "saturationPolarization_T" => 0.9,
      "saturationMagnetostriction" => 12.0e-6),
    "coating" => dict("material" => "polymer (example)", "thickness_m" => 2.0e-6))),
  "fixed" => dict("bias" => dict("@shape" => "cuboid", "dimensions_m" => [0.030, 0.006, 50.0e-6], "Br_T" => 0.3,
    "direction" => [1.0, 0.0, 0.0], "position_m" => [0.0, 0.0, 0.001], "u" => [1.0, 0.0, 0.0],
    "v" => [0.0, 1.0, 0.0])),
  "modeShapes" => dict("longitudinal1" => dict("strip" => ["s1"], "harmonic" => [1], "scale" => [1.0])))

# ------------------------------------------------------------------------------- synthetic measurements

"""
A measurement with the setup of torsion-array4.mmr: `modes` lists (id, type, unit, fNat_Hz, Q, amplitude_V);
every frame sends one tone at `fTx` on all four coils for `nTx` samples, pauses `nPause`, records `nRx`.
"""
function synthetic(path; id, sensor, design, modes, extra, fTx, notes, seed,
                   decimation = 500, nTx = 250, nPause = 25, nRx = 2000, numFrames = 10, period_s = 0.02)
  base = readFile(joinpath(DIR, "torsion-array4.mmr")).tree
  setup = deepcopy(base["setup"])
  setup["daq"]["decimation"] = decimation
  setup["daq"]["decimations"] = [decimation]
  fs = setup["daq"]["baseFrequency_Hz"] / decimation
  pos = [0.01, 0.006, 0.03]

  names = String[]; mnames = String[]; vals = Float64[]
  for m in modes, (n, v) in [("fNat_Hz", m.f), ("Q", m.Q)]
    push!(names, n); push!(mnames, m.id); push!(vals, v)
  end
  for (m, n, v) in extra
    push!(names, n); push!(mnames, m); push!(vals, v)
  end
  scene = dict("sensors" => dict(sensor => dict(
    "@serial" => "", "@notes" => "invented example sensor", "@order" => 0,
    "modes" => dict((m.id => dict("@type" => m.type, "@unit" => m.unit, "@order" => k - 1) for (k, m) in enumerate(modes))...),
    "parameters" => dict("mode" => mnames, "name" => names, "value" => vals, "uncertainty" => fill(NaN, length(vals)),
                         "fixed" => fill(false, length(vals)), "source" => fill("design", length(vals))),
    "pose" => dict("@kind" => "fixed", "@source" => "manual", "position_m" => reshape(pos, 3, 1),
                   "u" => reshape([1.0, 0.0, 0.0], 3, 1), "v" => reshape([0.0, 1.0, 0.0], 3, 1)),
    "design" => design)))

  sequence = dict("@name" => "pulsed $(round(fTx / 1e3; digits = 3)) kHz", "decimation" => decimation,
    "numFrames" => numFrames, "pattern" => fill("f", numFrames), "receiveMode" => "plain",
    "frameTypes" => dict("f" => dict("@order" => 0, "@purpose" => "general",
      "segments" => dict("samples" => [nTx, nPause, nRx], "tx" => [true, false, false], "rx" => ["off", "off", "record"]))),
    "tx" => dict("channel" => ["tx1", "tx2", "tx3", "tx4"], "frameType" => fill("f", 4), "segment" => zeros(Int, 4),
                 "waveform" => zeros(Int, 4)))

  tx = deepcopy(base["tx"])
  tx["tones"] = dict("f_Hz" => [fTx], "current_A" => [0.3], "phase_rad" => [0.0])

  # received signals: damped sinusoids from the start of the recording segment, plus white noise
  rng = MersenneTwister(seed)
  coilPos = base["setup"]["fieldSystems"]["plain"]["placements"]["position_m"]
  gain = [0.03^3 / sum(abs2, pos .- coilPos[:, c])^1.5 for c in 1:4]      # dipole-like fall-off with distance
  t0 = (nTx + nPause) / fs
  data = Array{Float32}(undef, nRx, 4, numFrames)
  for n in 1:numFrames, c in 1:4
    t = t0 .+ (0:nRx - 1) ./ fs
    v = zeros(nRx)
    for m in modes
      φ = 2π * rand(rng)
      v .+= m.amplitude_V .* exp.(-π * m.f / m.Q .* (t .- t0)) .* sin.(2π * m.f .* t .+ φ)
    end
    data[:, c, n] .= gain[c] .* v .+ 2e-6 .* randn(rng, nRx)
  end
  start = 0.1 .+ period_s .* (0:numFrames - 1)
  rx = dict("samplingFrequency_Hz" => fs, "data" => dict("f" => data),
            "frames" => dict("frame" => collect(0:numFrames - 1), "frameType" => fill("f", numFrames),
                             "row" => collect(0:numFrames - 1), "start_s" => collect(start)))

  tree = dict(
    "measurement" => dict("id" => UUID(id), "start" => DateTime(2026, 12, 19, 12), "operator" => "",
                          "notes" => notes, "system" => ""),
    "setup" => setup, "scene" => scene, "sequence" => sequence, "tx" => tx, "rx" => rx,
    "provenance" => dict("host" => "example", "software" => "", "setup" => "", "configHash" => ""))
  writeSchemaFile(path, loadSchema(schemaPath("mmr-measurement", "0.3")), tree)
end

# LCQ: the circuit (L = 1 mH, C = 23.6 nF, R = 2 Ω) and the quartz (its Butterworth-Van Dyke values)
L, C, R = 1.0e-3, 23.6e-9, 2.0
Lm, Cm, Rm = 7860.0, 3.0e-15, 35.0e3
fc, Qc = 1 / (2π * sqrt(L * C)), sqrt(L / C) / R
fq, Qq = 1 / (2π * sqrt(Lm * Cm)), sqrt(Lm / Cm) / Rm
synthetic(joinpath(DIR, "lc-array4.mmr"); id = "6a1f3c2e-8d4b-4f6e-9a1c-2b7e5d0c4a91", sensor = "lcq",
  design = lcDesign, fTx = fq, seed = 1,
  modes = [(id = "circuit", type = "electrical", unit = "C", f = fc, Q = Qc, amplitude_V = 2e-4),
           (id = "quartz", type = "electrical", unit = "C", f = fq, Q = Qq, amplitude_V = 5e-4)],
  extra = [("circuit", "L_H", L), ("circuit", "C_F", C), ("circuit", "R_Ohm", R)],
  notes = "Synthetic example: an invented LCQ sensor 3 cm above the 2 x 2 array; the received signals are " *
          "damped sinusoids at the modes of circuit and quartz plus noise, not a field simulation.")

# magnetoelastic strip: fundamental from length, Young's modulus, density and Poisson ratio
fme = 1 / (2 * 0.030) * sqrt(1.5e11 / (7900.0 * (1 - 0.3^2)))
synthetic(joinpath(DIR, "magnetoelastic-array4.mmr"); id = "c3e9b0a4-5f2d-4c8e-b7a6-1d4f8e2a6b53", sensor = "strip",
  design = meDesign, fTx = fme, seed = 2,
  modes = [(id = "longitudinal1", type = "longitudinal", unit = "m", f = fme, Q = 300.0, amplitude_V = 4e-4)],
  extra = [],
  notes = "Synthetic example: an invented magnetoelastic strip 3 cm above the 2 x 2 array; the received " *
          "signals are a damped sinusoid at its fundamental plus noise, not a field simulation.")

println("written: array4-fieldsystem.mmr, saddle-fieldsystem.mmr, magnetometer-fieldsystem.mmr, lc-array4.mmr, magnetoelastic-array4.mmr")
