"""
    MMRDataFormat

Reader and validator for the MMR Data Format, with HDF5.jl only. Files are read into a tree of plain
values and checked against a schema in the language `mmr-schema/1` (by default the one embedded in the
file). A tree is a Dict per HDF5 group (attributes under `"@name"`), the decoded value per dataset, and a
Dict of columns per table. Arrays keep the shapes of the specification (Julia order).
"""
module MMRDataFormat

using Dates, HDF5, TOML, UUIDs

export schemaPath, schemaMarkdown, FileSchema, loadSchema, embeddedSchema, readFile, validate, checkTree, getpath, coilSchema, readCoils

const SCHEMA_LANGUAGE = "mmr-schema/1"
const SCHEMA_KINDS = (:group, :dataset, :attribute, :table)
const SCHEMA_DTYPES = ("float32", "float64", "int16", "int32", "int64", "uint8", "bool", "string", "uuid", "datetime", "toml")
const SCHEMA_NUMBERS = Dict("float32" => Float32, "float64" => Float64, "int16" => Int16, "int32" => Int32,
                           "int64" => Int64, "uint8" => UInt8)
const SCHEMA_NODE_KEYS = ("path", "kind", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc",
                          "column", "chunk", "deflate", "rows")
const SCHEMA_COLUMN_KEYS = ("name", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc")

"One node of a schema; for a table, `columns` holds its columns and `rows` the dimension its row count binds."
struct NodeSpec
  path::String
  kind::Symbol
  dtype::String
  dtypes::Vector{String}
  enum::Vector{String}
  open::Bool
  shape::Vector{String}
  unit::String
  required::Bool
  default::Any
  since::VersionNumber
  doc::String
  columns::Vector{NodeSpec}
  rows::String
  pattern::Regex
end

"""
    FileSchema(text) / loadSchema(path)

A parsed schema: `format`, `version`, `title`, `doc`, `dimensions` (name → (doc, scope)), `nodes` in schema
order, and the `text` it was read from.
"""
struct FileSchema
  format::String
  version::VersionNumber
  title::String
  doc::String
  dimensions::Dict{String,NamedTuple{(:doc, :scope),Tuple{String,String}}}
  nodes::Vector{NodeSpec}
  text::String
end

loadSchema(path::AbstractString) = FileSchema(read(path, String))

function FileSchema(text::AbstractString)
  d = TOML.parse(text)
  get(d, "schema", "") == SCHEMA_LANGUAGE || throw(ArgumentError("schema: `schema = \"$SCHEMA_LANGUAGE\"` missing"))
  haskey(d, "format") && haskey(d, "version") || throw(ArgumentError("schema: `format` and `version` are required"))
  version = VersionNumber(d["version"])
  dims = Dict{String,NamedTuple{(:doc, :scope),Tuple{String,String}}}()
  for (k, v) in get(d, "dimensions", Dict())
    dims[k] = v isa AbstractString ? (doc = String(v), scope = "/") :
              (doc = String(get(v, "doc", "")), scope = String(get(v, "scope", "/")))
  end
  nodes = [nodeSpec(n, version, dims) for n in get(d, "node", [])]
  paths = [n.path for n in nodes]
  allunique(paths) || throw(ArgumentError("schema: node $(first(p for p in paths if count(==(p), paths) > 1)) given twice"))
  return FileSchema(String(d["format"]), version, String(get(d, "title", "")), String(get(d, "doc", "")), dims, nodes,
                    String(text))
end

function nodeSpec(n::AbstractDict, version, dims; column = false)
  where_ = column ? "column $(get(n, "name", "?"))" : "node $(get(n, "path", "?"))"
  extra = setdiff(keys(n), column ? SCHEMA_COLUMN_KEYS : SCHEMA_NODE_KEYS)
  isempty(extra) || throw(ArgumentError("schema, $where_: unknown keys $(join(sort(collect(extra)), ", "))"))
  path = String(column ? n["name"] : get(n, "path", ""))
  column || startswith(path, "/") || throw(ArgumentError("schema, $where_: the path must start with /"))
  kind = column ? :dataset : Symbol(get(n, "kind", occursin('@', path) ? "attribute" : "dataset"))
  kind in SCHEMA_KINDS || throw(ArgumentError("schema, $where_: kind must be one of $(join(SCHEMA_KINDS, ", "))"))
  enum = String.(get(n, "enum", String[]))
  dts = get(n, "dtype", isempty(enum) ? (kind in (:group, :table) ? "" : "float64") : "string")
  dtypes = dts isa AbstractVector ? String.(dts) : [String(dts)]
  for d in dtypes
    kind in (:group, :table) || d in SCHEMA_DTYPES || throw(ArgumentError("schema, $where_: unknown dtype $d"))
  end
  length(dtypes) == 1 || all(in(keys(SCHEMA_NUMBERS)), dtypes) ||
    throw(ArgumentError("schema, $where_: alternative element types must be numbers"))
  isempty(enum) || first(dtypes) == "string" || throw(ArgumentError("schema, $where_: an enumeration is a string"))
  shape = String.(string.(get(n, "shape", String[])))
  for s in shape
    tryparse(Int, s) !== nothing || haskey(dims, s) || throw(ArgumentError("schema, $where_: dimension $s is not declared"))
  end
  rows = String(get(n, "rows", ""))
  isempty(rows) || (kind === :table && haskey(dims, rows)) ||
    throw(ArgumentError("schema, $where_: rows names a declared dimension and is for tables only"))
  required = Bool(get(n, "required", !haskey(n, "default")))
  required && haskey(n, "default") && throw(ArgumentError("schema, $where_: a required node has no default"))
  since = VersionNumber(get(n, "since", string(VersionNumber(version.major, version.minor))))
  since <= version || throw(ArgumentError("schema, $where_: since $since is newer than the schema"))
  columns = [nodeSpec(c, version, dims; column = true) for c in get(n, "column", [])]
  kind === :table && isempty(columns) && throw(ArgumentError("schema, $where_: a table needs columns"))
  return NodeSpec(path, kind, first(dtypes), dtypes, enum, Bool(get(n, "open", false)), shape, String(get(n, "unit", "")),
                  required, get(n, "default", nothing), since, String(get(n, "doc", "")), columns, rows, pathPattern(path))
end

# "/rx/data/{frameType}" → ^/rx/data/([^/@]+)$
function pathPattern(path)
  quote_(t) = replace(t, r"([.^$|()\[\]*+?\\])" => s"\\\1")
  return Regex("^" * join(quote_.(split(path, r"\{[^}]+\}")), "([^/@]+)") * "\$")
end

nodeFor(s::FileSchema, path) = (i = findfirst(n -> occursin(n.pattern, path), s.nodes); i === nothing ? nothing : s.nodes[i])

# ---------------------------------------------------------------- values

function decodeValue(spec::NodeSpec, x, path, errs)
  dt = spec.dtype
  try
    if haskey(SCHEMA_NUMBERS, dt)
      (x isa Real || x isa AbstractArray{<:Real}) || (push!(errs, "$path: expected numbers ($dt), found $(typeof(x))"); return x)
      E = x isa AbstractArray ? eltype(x) : typeof(x)
      allowed = [SCHEMA_NUMBERS[d] for d in spec.dtypes]
      T = E in allowed ? E : first(allowed)
      return x isa Real ? convert(T, x) : convert(Array{T}, x)
    elseif dt == "bool"
      return x isa AbstractArray ? collect(Bool, x) : Bool(x)
    elseif dt == "string"
      v = x isa AbstractArray ? String.(x) : String(x)
      if !isempty(spec.enum) && !spec.open
        for e in (v isa AbstractArray ? v : [v])
          e in spec.enum || push!(errs, "$path: \"$e\" is not one of $(join(spec.enum, ", "))")
        end
      end
      return v
    elseif dt == "uuid"
      return x isa AbstractArray ? UUID.(x) : UUID(x)
    elseif dt == "datetime"
      return x isa AbstractArray ? DateTime.(x) : DateTime(x)
    elseif dt == "toml"
      x isa AbstractDict && return x
      return x isa AbstractArray ? [TOML.parse(String(e)) for e in x] : TOML.parse(String(x))
    end
  catch e
    push!(errs, "$path: cannot be read as $dt ($(first(sprint(showerror, e), 120)))")
  end
  return x
end

function columnDefault(c::NodeSpec, rows)
  c.default isa AbstractVector || return fill(c.default, rows)
  dims = [something(tryparse(Int, d), 0) for d in c.shape]
  any(iszero, dims) && return repeat(collect(c.default), 1, rows)
  return reshape(repeat(collect(c.default), rows), dims..., rows)
end

function bindDim!(s, dims, name, n, path, errs)
  key = (dimScope(s, name, path), name)
  haskey(dims, key) ? (dims[key] == n || push!(errs, "$path: dimension $name is $n here, $(dims[key]) elsewhere")) :
                      (dims[key] = n)
end

function checkShape(s::FileSchema, spec::NodeSpec, x, path, dims, errs; rows = nothing)
  shape = rows === nothing ? spec.shape : [spec.shape; "__rows"]
  if isempty(shape)
    x isa AbstractArray && push!(errs, "$path: expected a scalar, found an array of size $(size(x))")
    return
  end
  x isa AbstractArray || (push!(errs, "$path: expected $(length(shape)) dimensions, found a scalar"); return)
  ndims(x) == length(shape) || (push!(errs, "$path: expected $(length(shape)) dimensions, found $(ndims(x))"); return)
  for (i, name) in enumerate(shape)
    n = size(x, i)
    if name == "__rows"
      rows[] === nothing ? (rows[] = n) : rows[] == n || push!(errs, "$path: $n rows, the table has $(rows[])")
    elseif (k = tryparse(Int, name)) !== nothing
      n == k || push!(errs, "$path: dimension $i is $n, expected $k")
    else
      bindDim!(s, dims, name, n, path, errs)
    end
  end
end

function dimScope(s::FileSchema, name, path)
  scope = s.dimensions[name].scope
  scope == "/" && return "/"
  n = count(==('/'), scope)
  parts = split(path, '/')
  return join(parts[1:min(n + 1, length(parts))], '/')
end

# ---------------------------------------------------------------- trees

"""
    checkTree(schema, tree; version = schema.version, decode = false) -> (tree, problems, unknown)

Check a tree against the schema: element types, enumerations, shapes and dimensions, required nodes (a
node newer than `version` is not required), tables. With `decode`, values are decoded and missing optional
nodes get their default. Nodes the schema does not know are kept and listed in `unknown`.
"""
function checkTree(s::FileSchema, tree::AbstractDict; version::VersionNumber = s.version, decode::Bool = false)
  errs = String[]; unknown = String[]; dims = Dict{Tuple{String,String},Int}()
  out = walkTree(s, tree, "", errs, unknown, dims, decode)
  for spec in s.nodes
    parent, last = splitPath(spec.path)
    for (ppath, pnode) in instances(out, parent)
      pnode isa AbstractDict || continue
      occursin('{', last) && continue
      haskey(pnode, last) && continue
      if spec.default !== nothing
        pnode[last] = decode ? decodeValue(spec, spec.default, joinPath(ppath, last), errs) : spec.default
      elseif spec.required && spec.since <= version
        push!(errs, "$(joinPath(ppath, last)): required, missing")
      end
    end
  end
  return out, errs, unknown
end

splitPath(path) = (occursin('@', path) ? (i = findlast('@', path); (path[1:i-1], path[i:end])) :
                   (i = findlast('/', path); (path[1:max(i - 1, 0)], path[i+1:end])))
joinPath(p, last) = startswith(last, "@") ? (isempty(p) ? "/" : p) * last : p * "/" * last

function instances(tree, template)
  (isempty(template) || template == "/") && return [("", tree)]
  res = Tuple{String,Any}[("", tree)]
  for seg in split(template, '/'; keepempty = false)
    next = Tuple{String,Any}[]
    for (p, node) in res
      node isa AbstractDict || continue
      if startswith(seg, "{")
        for (k, v) in node
          k isa AbstractString && !startswith(k, "@") && v isa AbstractDict && push!(next, (p * "/" * k, v))
        end
      elseif haskey(node, seg)
        push!(next, (p * "/" * seg, node[seg]))
      end
    end
    res = next
  end
  return res
end

function walkTree(s, node::AbstractDict, path, errs, unknown, dims, decode)
  out = Dict{String,Any}()
  for (k, v) in node
    key = String(k)
    p = startswith(key, "@") ? (isempty(path) ? "/" : path) * key : path * "/" * key
    spec = nodeFor(s, p)
    if spec === nothing
      push!(unknown, p); out[key] = v
    elseif spec.kind === :group
      v isa AbstractDict ? (out[key] = walkTree(s, v, p, errs, unknown, dims, decode)) :
                           (push!(errs, "$p: expected a group"); out[key] = v)
    elseif spec.kind === :table
      out[key] = walkTable(s, spec, v, p, errs, dims, decode)
    else
      v isa AbstractDict && spec.dtype != "toml" && (push!(errs, "$p: expected a value, found a group"); out[key] = v; continue)
      x = decodeValue(spec, v, p, errs)
      checkShape(s, spec, x, p, dims, errs)
      out[key] = decode ? x : v
    end
  end
  return out
end

function walkTable(s, spec, v, path, errs, dims, decode)
  v isa AbstractDict || (push!(errs, "$path: expected a table (a group of columns)"); return v)
  out = Dict{String,Any}(); rows = Ref{Union{Nothing,Int}}(nothing)
  for c in spec.columns
    p = path * "/" * c.path
    if !haskey(v, c.path)
      c.required && push!(errs, "$p: required column, missing")
      continue
    end
    x = decodeValue(c, v[c.path], p, errs)
    x isa AbstractArray || (push!(errs, "$p: a column is an array"); continue)
    checkShape(s, c, x, p, dims, errs; rows)
    out[c.path] = decode ? x : v[c.path]
  end
  for (k, x) in v
    haskey(out, String(k)) || (out[String(k)] = x)
  end
  isempty(spec.rows) || rows[] === nothing || bindDim!(s, dims, spec.rows, rows[], path, errs)
  for c in spec.columns
    haskey(out, c.path) || c.default === nothing || rows[] === nothing || (out[c.path] = columnDefault(c, rows[]))
  end
  return out
end

# ---------------------------------------------------------------- files

"Everything below an HDF5 group as a plain tree: attributes under \"@name\", datasets as read."
function rawTree(g)
  d = Dict{String,Any}()
  for (k, v) in HDF5.attrs(g); d["@" * k] = v; end
  for k in keys(g)
    obj = g[k]
    d[k] = obj isa HDF5.Group ? rawTree(obj) : read(obj)
  end
  return d
end

"The schema a file carries in its dataset `/schema`."
embeddedSchema(path::AbstractString) = FileSchema(h5open(f -> read(f, "schema"), path, "r"))

"""
    readFile(path; schema = embeddedSchema(path), strict = true)
      -> (format, version, schema, tree, unknown, problems)

Read a file and check it against `schema`. The file's format must be the schema's and its version must have
the same major and minor number (0.3.x for a schema 0.3.y). Values are decoded and missing optional nodes get
their default. With `strict`, problems throw an `ArgumentError`.
"""
function readFile(path::AbstractString; schema::Union{Nothing,FileSchema} = nothing, strict::Bool = true)
  s = something(schema, embeddedSchema(path))
  raw, v = h5open(path, "r") do f
    a = HDF5.attrs(f)
    fmt = haskey(a, "format") ? a["format"] : ""
    fmt == s.format || throw(ArgumentError("$path: format \"$fmt\", expected \"$(s.format)\""))
    v = VersionNumber(a["version"])
    (v.major, v.minor) == (s.version.major, s.version.minor) ||
      throw(ArgumentError("$path: version $v cannot be read with the schema $(s.version) (other major or minor)"))
    rawTree(f), v
  end
  for k in ("@format", "@version", "schema"); delete!(raw, k); end
  tree, problems, unknown = checkTree(s, raw; version = v, decode = true)
  strict && !isempty(problems) && throw(ArgumentError("$path: " * join(problems, "; ")))
  return (format = s.format, version = v, schema = s, tree = tree, unknown = unknown, problems = problems)
end

"Problems of a file against `schema` (default: its embedded schema); empty if it is valid."
function validate(path::AbstractString; schema::Union{Nothing,FileSchema} = nothing)
  try
    return readFile(path; schema, strict = false).problems
  catch e
    e isa ArgumentError || rethrow()
    return [e.msg]
  end
end

"The value at a path such as `\"/rx/data/f\"` or `\"/setup/@id\"`."
function getpath(tree::AbstractDict, path::AbstractString)
  head, attr = occursin('@', path) ? split(path, '@'; limit = 2) : (path, "")
  node = tree
  for seg in split(head, '/'; keepempty = false)
    node = node[seg]
  end
  return isempty(attr) ? node : node["@" * attr]
end

include("schemadoc.jl")

# ---------------------------------------------------------------- coil systems

"""
    schemaPath(format, version) -> String

Path of a schema bundled with this package, e.g. `schemaPath("mmr-measurement", "0.3")`; the same files as in
`schema/` of the MMRDataFormat repository.
"""
schemaPath(format::AbstractString, version) = joinpath(@__DIR__, "..", "schemas", "$format-$version.toml")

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
