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
       validate, checkTree, getpath, bundledSchema, fieldSystemSchema, readFieldSystem

include("schema.jl")
include("files.jl")
include("schemadoc.jl")

"""
    schemaPath(format, version) -> String

Path of a schema bundled with this package, e.g. `schemaPath("mmr-measurement", "0.2")`; the same files as in
`schema/` of the MMRDataFormat repository.
"""
schemaPath(format::AbstractString, version) = joinpath(@__DIR__, "..", "schemas", "$format-$version.toml")

# ---------------------------------------------------------------- field systems

"The field-system schema (format `mmr-fieldsystem`) bundled with this package."
fieldSystemSchema(version = "0.1") = loadSchema(schemaPath("mmr-fieldsystem", version))

"""
    readFieldSystem(path; strict = true) -> (tree, problems)

Read a field system (format `mmr-fieldsystem`) from an HDF5 file and check it against the bundled schema, including
that placements name existing parts, channel rows existing channels and placements, and that magnetometers state their
sensitivity and only receive.
"""
function readFieldSystem(path::AbstractString; strict::Bool = true)
  r = readFile(path; schema = fieldSystemSchema(), strict = false)
  tree, problems = r.tree, r.problems
  append!(problems, fieldSystemReferences(tree))
  strict && !isempty(problems) && throw(ArgumentError("$path: " * join(problems, "; ")))
  return (tree = tree, problems = problems)
end

function fieldSystemReferences(tree)
  errs = String[]
  parts = keys(get(tree, "parts", Dict()))
  pl = get(tree, "placements", Dict())
  names = get(pl, "name", String[])
  for n in unique(names); count(==(n), names) > 1 && push!(errs, "/placements: placement $n given twice"); end
  for p in unique(get(pl, "part", String[])); p in parts || push!(errs, "/placements: part $p is not in /parts"); end
  magnetometers = [k for (k, p) in get(tree, "parts", Dict()) if get(p, "type", "") == "magnetometer"]
  for k in magnetometers
    haskey(tree["parts"][k], "magnetometer") || push!(errs, "/parts/$k: a magnetometer needs the group magnetometer")
  end
  for side in ("tx", "rx")
    g = get(tree, side, Dict())
    chans = get(get(g, "channels", Dict()), "name", String[])
    c = get(g, "wiring", Dict())
    for n in unique(get(c, "channel", String[])); n in chans || push!(errs, "/$side/wiring: channel $n is not in /$side/channels"); end
    for n in unique(get(c, "placement", String[])); n in names || push!(errs, "/$side/wiring: placement $n is not in /placements"); end
  end
  partOf = Dict(zip(names, get(pl, "part", String[])))
  for n in unique(get(get(get(tree, "tx", Dict()), "wiring", Dict()), "placement", String[]))
    get(partOf, n, "") in magnetometers && push!(errs, "/tx/wiring: placement $n is a magnetometer and cannot transmit")
  end
  return errs
end

end
