using MMRDataFormat, HDF5, Test, Dates, UUIDs, TOML

const ROOT = dirname(dirname(@__DIR__))
const EXAMPLE = joinpath(ROOT, "examples", "torsion-array4.mmr")
const SCHEMA = joinpath(ROOT, "schema", "mmr-measurement-0.2.toml")

# A copy of the example, changed by `f(file)`.
function broken(f)
  p = tempname() * ".mmr"
  cp(EXAMPLE, p)
  h5open(f, p, "r+")
  return p
end
hasProblem(p, needle) = any(contains(needle), validate(p))

function replaceDataset!(file, path, x)
  delete_object(file, path)
  file[path] = x
end

@testset "MMRDataFormat" begin
  @testset "example" begin
    @test validate(EXAMPLE) == String[]
    @test validate(EXAMPLE; schema = loadSchema(SCHEMA)) == String[]
    @test embeddedSchema(EXAMPLE).text == read(SCHEMA, String)
    r = readFile(EXAMPLE)
    @test r.format == "mmr-measurement" && (r.version.major, r.version.minor) == (0, 2)
    @test getpath(r.tree, "/measurement/id") isa UUID
    @test getpath(r.tree, "/measurement/start") isa DateTime
    @test getpath(r.tree, "/setup/@id") == "array4"
    data = getpath(r.tree, "/rx/data/f")                     # [S, C, F]
    @test size(data, 2) == length(getpath(r.tree, "/setup/rxChannels")["id"])
    @test size(data, 3) == length(getpath(r.tree, "/rx/frames")["frame"])
    @test getpath(r.tree, "/setup/fieldSystems/plain") isa AbstractDict
  end

  @testset "broken files" begin
    @test hasProblem(broken(f -> delete_object(f, "rx/samplingFrequency_Hz")), "samplingFrequency_Hz: required, missing")
    @test hasProblem(broken(f -> replaceDataset!(f, "rx/frames/start_s", read(f, "rx/frames/start_s")[1:end-1])),
                     "rows, the table has")
    @test hasProblem(broken(f -> (v = read(f, "sequence/frameTypes/f/segments/rx"); v[1] = "sometimes";
                                  replaceDataset!(f, "sequence/frameTypes/f/segments/rx", v))), "\"sometimes\" is not one of")
    @test hasProblem(broken(f -> (f["rx/dataScale_V"] = ones(3))), "dimension C")
    @test hasProblem(broken(f -> replaceDataset!(f, "setup/rxChannels/id", read(f, "setup/rxChannels/id")[1:3])),
                     "dimension C is")
    @test hasProblem(broken(f -> replaceDataset!(f, "rx/data/f", read(f, "rx/data/f")[:, :, 1])),
                     "expected 3 dimensions, found 2")
    @test hasProblem(broken(f -> (delete_attribute(f, "format"); attributes(f)["format"] = "something-else")), "format \"something-else\"")
    p = broken(f -> (f["extra/value"] = collect(1:3)))
    r = readFile(p)
    @test "/extra" in r.unknown && isempty(r.problems)
  end

  @testset "schema errors" begin
    head = "schema = \"mmr-schema/1\"\nformat = \"x\"\nversion = \"0.1\"\n[dimensions]\nC = \"c\"\n"
    @test_throws ArgumentError FileSchema("format = \"x\"\nversion = \"0.1\"")
    @test_throws ArgumentError FileSchema(head * "[[node]]\npath = \"/a\"\nshape = [\"D\"]\n")
    @test_throws ArgumentError FileSchema(head * "[[node]]\npath = \"/a\"\nrows = \"C\"\n")       # not a table
    @test_throws ArgumentError FileSchema(head * "[[node]]\npath = \"/a\"\nwhat = 1\n")
    @test FileSchema(head * "[[node]]\npath = \"/t\"\nkind = \"table\"\nrows = \"C\"\n[[node.column]]\nname = \"id\"\ndtype = \"string\"\n").nodes[1].rows == "C"
  end
end

@testset "field systems" begin
  @test fieldSystemSchema().text == read(joinpath(ROOT, "schema", "mmr-fieldsystem-0.1.toml"), String)
  files = filter(endswith("-fieldsystem.mmr"), readdir(joinpath(ROOT, "examples"); join = true))
  @test length(files) >= 2
  for f in files
    @test readFieldSystem(f; strict = false).problems == String[]
  end
  t = readFieldSystem(joinpath(ROOT, "examples", "saddle-fieldsystem.mmr")).tree
  @test size(t["placements"]["position_m"]) == (3, 5)                 # [3, P]
  @test t["placements"]["resistance_Ohm"][1] == 1.62 && all(isnan, t["placements"]["resistance_Ohm"][2:end])
  @test t["parts"]["saddle"]["winding"]["layers"] == [5, 2]
  bad = readFieldSystem(joinpath(ROOT, "examples", "array4-fieldsystem.mmr")).tree
  bad["rx"]["wiring"]["channel"][4] = "rx5"; bad["rx"]["wiring"]["placement"][4] = "c99"
  p = MMRDataFormat.fieldSystemReferences(bad)
  @test any(contains("channel rx5 is not in /rx/channels"), p)
  @test any(contains("placement c99 is not in /placements"), p)
  mag = readFieldSystem(joinpath(ROOT, "examples", "magnetometer-fieldsystem.mmr")).tree
  @test mag["parts"]["fluxgate"]["magnetometer"]["measures"] == "component" && mag["parts"]["opm"]["magnetometer"]["offset_V"] == 0.0
  @test isequal(mag["placements"]["sensitivity_VperT"][1:4], [NaN, NaN, 1.02e5, NaN])
  push!(mag["tx"]["wiring"]["channel"], "drive"); push!(mag["tx"]["wiring"]["placement"], "fg1x")
  delete!(mag["parts"]["opm"], "magnetometer")
  p = MMRDataFormat.fieldSystemReferences(mag)
  @test any(contains("fg1x is a magnetometer and cannot transmit"), p) && any(contains("/parts/opm: a magnetometer needs"), p)
  bad["parts"]["square"]["type"] = "spiral"
  _, p, _ = checkTree(fieldSystemSchema(), bad)
  @test any(contains("\"spiral\" is not one of"), p)
end

@testset "bundled schemas" begin
  published = filter(endswith(".toml"), readdir(joinpath(ROOT, "schema")))
  @test sort(published) == sort(readdir(joinpath(pkgdir(MMRDataFormat), "schemas")))
  for f in published
    format, version = match(r"^(.*)-(\d+\.\d+)\.toml$", f).captures
    @test read(schemaPath(format, version), String) == read(joinpath(ROOT, "schema", f), String)
    # the readable specification next to the schema is generated from it
    @test read(joinpath(ROOT, "schema", replace(f, ".toml" => ".md")), String) == schemaMarkdown(loadSchema(schemaPath(format, version)))
  end
end

@testset "profiles" begin
  core = FileSchema("""
    schema = "mmr-schema/1"
    format = "test-core"
    version = "0.3"
    [[node]]
    path = "/things"
    kind = "group"
    [[node]]
    path = "/things/{thing}"
    kind = "group"
    [[node]]
    path = "/things/{thing}/pose_m"
    shape = ["3"]
    [[node]]
    path = "/things/{thing}/design"
    kind = "group"
    profile = true
    [[node]]
    path = "/things/{thing}/design@profile"
    dtype = "string"
    [[node]]
    path = "/things/{thing}/design@profileVersion"
    dtype = "string"
    """)
  prof = FileSchema("""
    schema = "mmr-schema/1"
    format = "mmr-profile-spring"
    version = "0.1"
    [dimensions]
    N = "coefficients"
    [[node]]
    path = "/stiffness_Npm"
    [[node]]
    path = "/coefficients"
    shape = ["N"]
    [[node]]
    path = "/linear"
    dtype = "bool"
    default = true
    """)
  schemas(format, ver) = format == "mmr-profile-spring" && ver == "0.1" ? prof : nothing
  thing(d) = Dict{String,Any}("things" => Dict{String,Any}("a" => Dict{String,Any}("pose_m" => [0.0, 0.0, 1.0], "design" => d)))
  good = Dict{String,Any}("@profile" => "spring", "@profileVersion" => "0.1", "stiffness_Npm" => 2.5, "coefficients" => [1.0, 2.0])
  used = Set{Tuple{String,String}}()
  t, errs, unknown = checkTree(core, thing(good); decode = true, schemas, used)
  @test isempty(errs) && isempty(unknown) && used == Set([("mmr-profile-spring", "0.1")])
  @test t["things"]["a"]["design"]["linear"] === true                          # profile default
  # errors carry the full path
  _, errs, _ = checkTree(core, thing(merge(good, Dict("stiffness_Npm" => "stiff"))); schemas)
  @test any(startswith("/things/a/design/stiffness_Npm: expected numbers"), errs)
  _, errs, _ = checkTree(core, thing(delete!(copy(good), "coefficients")); schemas)
  @test any(==("/things/a/design/coefficients: required, missing"), errs)
  # an unknown profile is kept unchecked and reported as unknown
  t, errs, unknown = checkTree(core, thing(merge(good, Dict("@profile" => "other"))); schemas)
  @test isempty(errs) && unknown == ["/things/a/design (mmr-profile-other 0.1)"] && t["things"]["a"]["design"]["stiffness_Npm"] == 2.5
  # written files carry the profile schema and read back without the bundled one
  path = writeSchemaFile(tempname() * ".h5", core, thing(good); schemas)
  @test HDF5.h5open(f -> read(f, "subschemas/mmr-profile-spring-0.1"), path) == prof.text
  r = readFile(path)
  @test isempty(r.problems) && r.tree["things"]["a"]["design"]["coefficients"] == [1.0, 2.0]
  @test r.tree["things"]["a"]["design"]["linear"] === true
  @test !haskey(r.tree, "subschemas")
  @test_throws ArgumentError FileSchema(replace(core.text, "path = \"/things/{thing}/pose_m\"" => "path = \"/things/{thing}/pose_m\"\nprofile = true"))
  @test occursin("Profile mount point", schemaMarkdown(core))
end

@testset "profile examples" begin
  core = FileSchema("""
    schema = "mmr-schema/1"
    format = "test-core"
    version = "0.3"
    [[node]]
    path = "/sensors"
    kind = "group"
    [[node]]
    path = "/sensors/{sensor}"
    kind = "group"
    [[node]]
    path = "/sensors/{sensor}/design"
    kind = "group"
    profile = true
    [[node]]
    path = "/sensors/{sensor}/design@profile"
    dtype = "string"
    [[node]]
    path = "/sensors/{sensor}/design@profileVersion"
    dtype = "string"
    [[node]]
    path = "/sensors/{sensor}/design@id"
    dtype = "string"
    [[node]]
    path = "/sensors/{sensor}/design@name"
    dtype = "string"
    [[node]]
    path = "/sensors/{sensor}/design@version"
    dtype = "string"
    """)
  sensor(d) = Dict{String,Any}("sensors" => Dict{String,Any}("a" => Dict{String,Any}("design" => d)))
  example(f, s) = readFile(joinpath(ROOT, "examples", f)).tree["scene"]["sensors"][s]["design"]
  for (f, s) in (("lc-array4.mmr", "lcq"), ("magnetoelastic-array4.mmr", "strip"))
    d = example(f, s)
    used = Set{Tuple{String,String}}()
    _, errs, unknown = checkTree(core, sensor(d); decode = true, used)
    @test isempty(errs) && isempty(unknown) && used == Set([("mmr-profile-" * d["@profile"], d["@profileVersion"])])
  end
  me = example("magnetoelastic-array4.mmr", "strip")
  delete!(me["strips"]["s1"]["material"], "youngsModulus_Pa")
  _, errs, _ = checkTree(core, sensor(me))
  @test any(==("/sensors/a/design/strips/s1/material/youngsModulus_Pa: required, missing"), errs)
  lc = example("lc-array4.mmr", "lcq")
  @test lc["coil"]["outline"]["cornerRadius_m"] == 0.0                # profile default, filled in on reading
  lc["elements"]["q1"]["@connection"] = "diagonal"
  _, errs, _ = checkTree(core, sensor(lc))
  @test any(contains("\"diagonal\" is not one of"), errs)
end

@testset "embedded formats" begin
  core = FileSchema("""
    schema = "mmr-schema/1"
    format = "test-core"
    version = "0.3"
    [[node]]
    path = "/systems"
    kind = "group"
    [[node]]
    path = "/systems/{system}"
    kind = "group"
    embed = "mmr-fieldsystem-0.1"
    [[node]]
    path = "/systems/{system}@note"
    dtype = "string"
    default = ""
    """)
  coils, problems = readFieldSystem(joinpath(@__DIR__, "..", "..", "examples", "array4-fieldsystem.mmr"))
  @test isempty(problems)
  tree = Dict{String,Any}("systems" => Dict{String,Any}("a" => merge(Dict{String,Any}("@note" => "x"), coils)))
  used = Set{Tuple{String,String}}()
  _, errs, unknown = checkTree(core, tree; used)
  @test isempty(errs) && isempty(unknown) && used == Set([("mmr-fieldsystem", "0.1")])
  bad = deepcopy(tree); delete!(bad["systems"]["a"], "placements")
  _, errs, _ = checkTree(core, bad)
  @test any(==("/systems/a/placements: required, missing"), errs)
  path = writeSchemaFile(tempname() * ".h5", core, tree)
  @test HDF5.h5open(f -> haskey(f, "subschemas/mmr-fieldsystem-0.1"), path)
  r = readFile(path)
  @test isempty(r.problems) && isempty(r.unknown)
  a = r.tree["systems"]["a"]
  @test a["@note"] == "x" && a["placements"]["name"] == coils["placements"]["name"]
  @test a["placements"]["position_m"] ≈ coils["placements"]["position_m"]
  @test occursin("`mmr-fieldsystem` 0.1 tree", schemaMarkdown(core))
  @test_throws ArgumentError FileSchema(replace(core.text, "embed = \"mmr-fieldsystem-0.1\"" => "embed = \"mmr-fieldsystem\""))
end
