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
       validate, checkTree, getpath, bundledSchema, coilSchema, readCoils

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

"""
    readCoils(path; strict = true) -> (tree, problems)

Read a coil system (format `mmr-coils`) from an HDF5 file and check it against the bundled schema, including
that placements name existing parts and channel rows existing channels and placements.
"""
function readCoils(path::AbstractString; strict::Bool = true)
  r = readFile(path; schema = coilSchema(), strict = false)
  tree, problems = r.tree, r.problems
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
