"""
    MMRDataFormat

Reader, writer and validator for the MMR Data Format, with HDF5.jl only. Files are read into a tree of
plain values and checked against a schema in the language `mmr-schema/1` (by default the one embedded in
the file). A tree is a Dict per HDF5 group (attributes under `"@name"`), the decoded value per dataset, and a
Dict of columns per table. Arrays keep the shapes of the specification (Julia order).
"""
module MMRDataFormat

using Dates, HDF5, TOML, UUIDs

export schemaPath, schemaMarkdown, FileSchema, loadSchema, embeddedSchema, readFile, readSchemaFile, writeSchemaFile,
       validate, checkTree, getpath, bundledProfile, coilSchema, readCoils

include("schema.jl")
include("files.jl")
include("schemadoc.jl")

"""
    schemaPath(format, version) -> String

Path of a schema bundled with this package, e.g. `schemaPath("mmr-measurement", "0.3")`; the same files as in
`schema/` of the MMRDataFormat repository.
"""
schemaPath(format::AbstractString, version) = joinpath(@__DIR__, "..", "schemas", "$format-$version.toml")

# ---------------------------------------------------------------- coil systems

"The coil schema (format `mmr-coils`) bundled with this package."
coilSchema(version = "0.1") = loadSchema(schemaPath("mmr-coils", version))

# TOML lists as arrays in Julia order: the innermost list runs over the first dimension.
tomlArray(v::AbstractVector) =
  isempty(v) ? Float64[] :
  all(e -> e isa AbstractVector, v) ? reduce(hcat, [tomlArray(e) for e in v]) :
  all(e -> e isa Integer, v) ? Int64.(v) :
  all(e -> e isa Real, v) ? Float64.(v) :
  all(e -> e isa AbstractString, v) ? String.(v) : v

function tomlTree(s, node::AbstractDict, path = "")
  out = Dict{String,Any}()
  for (k, v) in node
    p = path * "/" * k
    spec = nodeFor(s, p)
    if spec !== nothing && spec.kind === :table && v isa AbstractVector
      out[k] = tableColumns(spec, v)
    elseif v isa AbstractDict && !(spec !== nothing && spec.dtype == "toml")
      out[k] = tomlTree(s, v, p)
    else
      out[k] = v isa AbstractVector ? tomlArray(v) : v
    end
  end
  return out
end

# A table written as rows (inline tables) as columns; rows without an optional column get its default.
function tableColumns(spec, rows)
  cols = Dict{String,Any}()
  for c in spec.columns
    has = [haskey(r, c.path) for r in rows]
    if all(has) || (any(has) && c.default !== nothing)
      cols[c.path] = tomlArray([get(r, c.path, c.default) for r in rows])
    end
  end
  return cols
end

"""
    readCoils(path; strict = true) -> (tree, problems)

Read a coil system (format `mmr-coils`) from a TOML or an HDF5 file and check it against the bundled schema,
including that placements name existing parts and channel rows existing channels and placements.
"""
function readCoils(path::AbstractString; strict::Bool = true)
  s = coilSchema()
  if endswith(path, ".toml")
    raw = TOML.parsefile(path)
    get(raw, "format", "") == s.format || throw(ArgumentError("$path: format must be \"$(s.format)\""))
    v = VersionNumber(get(raw, "version", "0"))
    (v.major, v.minor) == (s.version.major, s.version.minor) ||
      throw(ArgumentError("$path: version $v cannot be read with the schema $(s.version)"))
    delete!(raw, "format"); delete!(raw, "version")
    tree, problems, _ = checkTree(s, tomlTree(s, raw); version = v, decode = true)
  else
    r = readFile(path; schema = s, strict = false)
    tree, problems = r.tree, r.problems
  end
  append!(problems, coilReferences(tree))
  strict && !isempty(problems) && throw(ArgumentError("$path: " * join(problems, "; ")))
  return (tree = tree, problems = problems)
end

function coilReferences(tree)
  errs = String[]
  parts = keys(get(tree, "parts", Dict()))
  pl = get(tree, "placements", Dict())
  names = get(pl, "name", String[])
  for n in unique(names); count(==(n), names) > 1 && push!(errs, "/placements: placement $n given twice"); end
  for p in unique(get(pl, "part", String[])); p in parts || push!(errs, "/placements: part $p is not in /parts"); end
  for side in ("tx", "rx")
    g = get(tree, side, Dict())
    chans = get(get(g, "channels", Dict()), "name", String[])
    c = get(g, "coils", Dict())
    for n in unique(get(c, "channel", String[])); n in chans || push!(errs, "/$side/coils: channel $n is not in /$side/channels"); end
    for n in unique(get(c, "placement", String[])); n in names || push!(errs, "/$side/coils: placement $n is not in /placements"); end
  end
  return errs
end

end
