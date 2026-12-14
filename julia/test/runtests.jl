using MMRDataFormat, HDF5, Test, Dates, UUIDs

const ROOT = dirname(dirname(@__DIR__))
const EXAMPLE = joinpath(ROOT, "examples", "torsion-array4.mmr")
const SCHEMA = joinpath(ROOT, "schema", "mmr-measurement-0.3.toml")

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
    @test r.format == "mmr-measurement" && (r.version.major, r.version.minor) == (0, 3)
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

@testset "coil systems" begin
  @test coilSchema().text == read(joinpath(ROOT, "schema", "mmr-coils-0.1.toml"), String)
  for f in filter(endswith(".coils.toml"), readdir(joinpath(ROOT, "examples"); join = true))
    @test readCoils(f; strict = false).problems == String[]
  end
  t = readCoils(joinpath(ROOT, "examples", "saddle.coils.toml")).tree
  @test size(t["placements"]["position_m"]) == (3, 5)                 # [3, P]
  @test t["placements"]["resistance_Ohm"][1] == 1.62 && all(isnan, t["placements"]["resistance_Ohm"][2:end])
  @test t["parts"]["saddle"]["winding"]["layers"] == [5, 2]
  bad = tempname() * ".coils.toml"
  write(bad, replace(read(joinpath(ROOT, "examples", "array4.coils.toml"), String),
                     "{ channel = \"rx4\", placement = \"c22\" }" => "{ channel = \"rx5\", placement = \"c99\" }",
                     "type = \"coil\"" => "type = \"spiral\""))
  p = readCoils(bad; strict = false).problems
  @test any(contains("channel rx5 is not in /rx/channels"), p)
  @test any(contains("placement c99 is not in /placements"), p)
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
