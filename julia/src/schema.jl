# File formats defined by a schema. A schema (TOML, language "mmr-schema/1") lists the HDF5 nodes of a
# format in order: path, kind, element type, shape, unit, whether required, default, the version that
# added it, and its documentation. The engine checks a tree of plain values against a schema; files.jl
# reads and writes such trees. A tree is a Dict per group (attributes under "@name"), the decoded value
# per dataset, and a Dict of columns per table.
#
# A group node can mount another schema: its content (apart from the nodes the schema itself declares below
# it) is defined by that schema, whose paths are relative to the mount point. With `profile = true` the
# group's attributes @profile and @profileVersion name a profile schema (format mmr-profile-<name>); with
# `embed = "<format>-<major.minor>"` the schema is fixed (e.g. a field system, mmr-fieldsystem-0.1).
#
# Shapes are given in Julia's order (first index fastest); C and NumPy readers see them reversed.

const SCHEMA_LANGUAGE = "mmr-schema/1"
const SCHEMA_KINDS = (:group, :dataset, :attribute, :table)
const SCHEMA_DTYPES = ("float32", "float64", "int16", "int32", "int64", "uint8", "bool", "string", "uuid", "datetime", "toml")
const SCHEMA_NUMBERS = Dict("float32" => Float32, "float64" => Float64, "int16" => Int16, "int32" => Int32,
                           "int64" => Int64, "uint8" => UInt8)
const SCHEMA_NODE_KEYS = ("path", "kind", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc",
                          "column", "chunk", "deflate", "rows", "profile", "embed")
const SCHEMA_COLUMN_KEYS = ("name", "dtype", "enum", "open", "shape", "unit", "required", "default", "since", "doc")

"One node of a schema; for a table, `columns` holds its columns (`path` is the column name; the rows are an extra last dimension) and `rows` the dimension its row count binds."
struct NodeSpec
  path::String
  kind::Symbol
  dtype::String
  enum::Vector{String}
  open::Bool
  shape::Vector{String}
  unit::String
  required::Bool
  default::Any
  since::VersionNumber
  doc::String
  columns::Vector{NodeSpec}
  chunk::Vector{String}
  deflate::Int
  pattern::Regex
  dtypes::Vector{String}     # element types allowed; values of another type are converted to the first (dtype)
  rows::String
  profile::Bool              # a mount point for a profile schema
  embed::String              # a mount point for this schema ("<format>-<major.minor>"), or ""
end

isMount(spec) = spec.profile || !isempty(spec.embed)

"""
    FileSchema(text) / loadSchema(path)

A parsed schema: `format` (e.g. `"mmr-measurement"`), `version`, `title`, `doc`, `dimensions`
(name → (doc, scope)), `nodes` in schema order, and the `text` it was read from (embedded in every file
written with it).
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
    dims[k] = v isa AbstractString ? (doc = String(v), scope = "/") : (doc = String(get(v, "doc", "")), scope = String(get(v, "scope", "/")))
  end
  nodes = [nodeSpec(n, version, dims) for n in get(d, "node", [])]
  paths = [n.path for n in nodes]
  allunique(paths) || throw(ArgumentError("schema: node $(first(p for p in paths if count(==(p), paths) > 1)) given twice"))
  return FileSchema(String(d["format"]), version, String(get(d, "title", "")), String(get(d, "doc", "")), dims, nodes,
                    String(text))
end

function nodeSpec(n::AbstractDict, version, dims; column = false)
  where_ = column ? "column $(get(n, "name", "?"))" : "node $(get(n, "path", "?"))"
  allowed = column ? SCHEMA_COLUMN_KEYS : SCHEMA_NODE_KEYS
  extra = setdiff(keys(n), allowed)
  isempty(extra) || throw(ArgumentError("schema, $where_: unknown keys $(join(sort(collect(extra)), ", "))"))
  path = String(column ? n["name"] : get(n, "path", ""))
  column || startswith(path, "/") || throw(ArgumentError("schema, $where_: the path must start with /"))
  kind = column ? :dataset : Symbol(get(n, "kind", occursin('@', path) ? "attribute" : "dataset"))
  kind in SCHEMA_KINDS || throw(ArgumentError("schema, $where_: kind must be one of $(join(SCHEMA_KINDS, ", "))"))
  enum = String.(get(n, "enum", String[]))
  dts = get(n, "dtype", isempty(enum) ? (kind in (:group, :table) ? "" : "float64") : "string")
  dtypes = dts isa AbstractVector ? String.(dts) : [String(dts)]
  dtype = first(dtypes)
  for d in dtypes
    kind in (:group, :table) || d in SCHEMA_DTYPES || throw(ArgumentError("schema, $where_: unknown dtype $d"))
  end
  length(dtypes) == 1 || all(in(keys(SCHEMA_NUMBERS)), dtypes) ||
    throw(ArgumentError("schema, $where_: alternative element types must be numbers"))
  isempty(enum) || dtype == "string" || throw(ArgumentError("schema, $where_: an enumeration is a string"))
  shape = String.(string.(get(n, "shape", String[])))
  for s in shape
    tryparse(Int, s) !== nothing || haskey(dims, s) || throw(ArgumentError("schema, $where_: dimension $s is not declared"))
  end
  rows = String(get(n, "rows", ""))
  isempty(rows) || (kind === :table && haskey(dims, rows)) ||
    throw(ArgumentError("schema, $where_: rows names a declared dimension and is for tables only"))
  required = Bool(get(n, "required", !haskey(n, "default")))
  required && haskey(n, "default") && throw(ArgumentError("schema, $where_: a required node has no default"))
  since = VersionNumber(get(n, "since", string(seriesStart(version))))   # nodes added in a patch version say so
  since <= version || throw(ArgumentError("schema, $where_: since $since is newer than the schema"))
  columns = [nodeSpec(c, version, dims; column = true) for c in get(n, "column", [])]
  kind === :table && isempty(columns) && throw(ArgumentError("schema, $where_: a table needs columns"))
  profile = Bool(get(n, "profile", false))
  embed = String(get(n, "embed", ""))
  !(profile || !isempty(embed)) || kind === :group || throw(ArgumentError("schema, $where_: only a group can be a mount point"))
  !(profile && !isempty(embed)) || throw(ArgumentError("schema, $where_: profile and embed exclude each other"))
  isempty(embed) || splitSchemaName(embed) !== nothing || throw(ArgumentError("schema, $where_: embed is \"<format>-<major.minor>\""))
  chunk = String.(string.(get(n, "chunk", String[])))
  isempty(chunk) || length(chunk) == length(shape) || throw(ArgumentError("schema, $where_: chunk must have one entry per dimension"))
  return NodeSpec(path, kind, dtype, enum, Bool(get(n, "open", false)), shape, String(get(n, "unit", "")), required,
                  get(n, "default", nothing), since, String(get(n, "doc", "")), columns, chunk, Int(get(n, "deflate", 0)),
                  pathPattern(path), dtypes, rows, profile, embed)
end

"First version of the minor series of `v` (0.3.0 for 0.3.2): readers of the series read all of its files."
seriesStart(v::VersionNumber) = VersionNumber(v.major, v.minor)

# "/rx/{frameType}/data" → ^/rx/([^/@]+)/data$
function pathPattern(path)
  quote_(t) = replace(t, r"([.^$|()\[\]*+?\\])" => s"\\\1")
  return Regex("^" * join(quote_.(split(path, r"\{[^}]+\}")), "([^/@]+)") * "\$")
end

nodeFor(s::FileSchema, path) = (i = findfirst(n -> occursin(n.pattern, path), s.nodes); i === nothing ? nothing : s.nodes[i])

# ---------------------------------------------------------------- values

# Decoded value of a stored one (dtype as in the schema); problems are pushed to `errs`.
function decodeValue(spec::NodeSpec, x, path, errs)
  dt = spec.dtype
  try
    if haskey(SCHEMA_NUMBERS, dt)
      (x isa Real || x isa AbstractArray{<:Real}) || (push!(errs, "$path: expected numbers ($dt), found $(typeof(x))"); return x)
      T = numberType(spec, x)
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
      x isa AbstractArray && return [e isa AbstractString ? TOML.parse(String(e)) : tomlValue(e) for e in x]   # a column
      x isa AbstractString && return TOML.parse(String(x))
      return tomlValue(x)                       # a value, in a tree checked before writing
    end
  catch e
    push!(errs, "$path: cannot be read as $dt ($(first(sprint(showerror, e), 120)))")
  end
  return x
end

# Stored form of a value: numbers converted to the dtype, the others as strings or UInt8.
function encodeValue(spec::NodeSpec, x, path)
  dt = spec.dtype
  dt == "bool" && return x isa AbstractArray ? UInt8.(x) : UInt8(x)
  dt in ("uuid", "datetime") && return x isa AbstractArray ? string.(x) : string(x)
  dt == "toml" && return x isa AbstractArray ? [sprint(TOML.print, tomlValue(e)) for e in x] : sprint(TOML.print, tomlValue(x))
  dt == "string" && return x isa AbstractArray ? String.(string.(x)) : String(string(x))
  T = numberType(spec, x)
  return x isa AbstractArray ? convert(Array{T}, x) : convert(T, x)
end

# The element type x keeps if the schema allows it, otherwise the schema's first.
function numberType(spec::NodeSpec, x)
  E = x isa AbstractArray ? eltype(x) : typeof(x)
  allowed = [SCHEMA_NUMBERS[d] for d in spec.dtypes]
  return E in allowed ? E : first(allowed)
end

# A free-form value as TOML can hold it: a table at the top; NamedTuples become tables, symbols
# strings, tuples lists; an entry that is `nothing` is left out (absent means nothing).
function tomlValue(x)
  x isa Union{AbstractDict,NamedTuple} || throw(ArgumentError("a TOML value is a table (Dict or NamedTuple), not $(typeof(x))"))
  return tomlEntry(x)
end
tomlEntry(x::Union{AbstractDict,NamedTuple}) =
  Dict{String,Any}(string(k) => tomlEntry(v) for (k, v) in pairs(x) if v !== nothing)
tomlEntry(x::Symbol) = String(x)
tomlEntry(x::Union{AbstractVector,Tuple}) =
  any(isnothing, x) ? throw(ArgumentError("TOML has no `nothing` inside a list")) : [tomlEntry(v) for v in x]
tomlEntry(x::AbstractMatrix) = [tomlEntry(collect(r)) for r in eachrow(x)]
tomlEntry(x::Union{Bool,Integer,AbstractFloat,AbstractString,DateTime,Date}) = x
tomlEntry(x::UUID) = string(x)
tomlEntry(x) = throw(ArgumentError("a value of type $(typeof(x)) cannot be stored as TOML"))

# A column's default for every row. A default with a shape is given flattened (first index fastest).
function columnDefault(c::NodeSpec, rows)
  c.default isa AbstractVector || return fill(c.default, rows)
  dims = [something(tryparse(Int, d), 0) for d in c.shape]
  any(iszero, dims) && return repeat(collect(c.default), 1, rows)
  return reshape(repeat(collect(c.default), rows), dims..., rows)
end

# Shape check against the schema; named dimensions are bound per scope and must agree.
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

function bindDim!(s, dims, name, n, path, errs)
  key = (dimScope(s, name, path), name)
  haskey(dims, key) ? (dims[key] == n || push!(errs, "$path: dimension $name is $n here, $(dims[key]) elsewhere")) :
                      (dims[key] = n)
end

# The concrete prefix of `path` that the dimension's scope template matches (the scope "/" is global).
function dimScope(s::FileSchema, name, path)
  scope = s.dimensions[name].scope
  scope == "/" && return "/"
  n = count(==('/'), scope)
  parts = split(path, '/')
  return join(parts[1:min(n + 1, length(parts))], '/')
end

# ---------------------------------------------------------------- trees

"""
    checkTree(schema, tree; version = schema.version, decode = false, schemas = bundledSchema, used = nothing)
      -> (tree, problems, unknown)

Check a tree against the schema: element types, enumerations, shapes and dimensions, required nodes
(a node newer than `version` is not required), tables. With `decode`, stored values are decoded and
missing optional nodes with a default (or newer than `version`) get it. Nodes the schema does not know
are kept and listed in `unknown`.

The content of a mount point is checked against `schemas(format, version)` (a `FileSchema`, or `nothing` if
the schema is not known: then the content is kept unchecked and the mount point listed in `unknown`). The
schemas found are added to `used` (a `Set` of (format, version)) if given.
"""
function checkTree(s::FileSchema, tree::AbstractDict; version::VersionNumber = s.version, decode::Bool = false,
                   schemas = bundledSchema, used = nothing)
  errs = String[]; unknown = String[]; dims = Dict{Tuple{String,String},Int}()
  ctx = (errs = errs, unknown = unknown, dims = dims, decode = decode, schemas = schemas, used = used)
  out = walkTree(s, tree, "", ctx)
  # required nodes and defaults, for every instance of their parent
  for spec in s.nodes
    parent, last = splitPath(spec.path)
    for (ppath, pnode) in instances(out, parent)
      pnode isa AbstractDict || continue
      occursin('{', last) && continue                                # repeated: any number, also none
      haskey(pnode, last) && continue
      if spec.default !== nothing
        pnode[last] = decode ? decodeValue(spec, spec.default, ppath * "/" * last, errs) : spec.default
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

# Concrete paths (and their subtrees) of a parent template in the tree; "" is the root.
function instances(tree, template)
  (isempty(template) || template == "/") && return [("", tree)]
  res = [("", tree)]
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

childPath(path, key) = startswith(key, "@") ? (isempty(path) ? "/" : path) * key : path * "/" * key

function walkTree(s, node::AbstractDict, path, ctx)
  out = Dict{String,Any}()
  for (k, v) in node
    key = String(k)
    p = childPath(path, key)
    spec = nodeFor(s, p)
    if spec === nothing
      push!(ctx.unknown, p); out[key] = v
    elseif spec.kind === :group
      if !(v isa AbstractDict)
        push!(ctx.errs, "$p: expected a group"); out[key] = v
      elseif isMount(spec)
        out[key] = walkMount(s, spec, v, p, ctx)
      else
        out[key] = walkTree(s, v, p, ctx)
      end
    elseif spec.kind === :table
      out[key] = walkTable(s, spec, v, p, ctx.errs, ctx.dims, ctx.decode)
    else
      v isa Union{AbstractDict,NamedTuple} && spec.dtype != "toml" && (push!(ctx.errs, "$p: expected a value, found a group"); out[key] = v; continue)
      x = decodeValue(spec, v, p, ctx.errs)              # also when only checking: types and enumerations
      checkShape(s, spec, x, p, ctx.dims, ctx.errs)
      out[key] = ctx.decode ? x : v
    end
  end
  return out
end

"Profile named by a mount point's attributes, as (name, version) strings; nothing if not named."
function profileOf(v::AbstractDict)
  name = get(v, "@profile", nothing); ver = get(v, "@profileVersion", nothing)
  name isa AbstractString && ver isa AbstractString || return nothing
  return (String(name), String(ver))
end

"\"mmr-fieldsystem-0.1\" as (\"mmr-fieldsystem\", \"0.1\"); nothing if it has no version."
function splitSchemaName(name::AbstractString)
  i = findlast('-', name)
  i === nothing && return nothing
  tryparse(VersionNumber, name[i+1:end]) === nothing && return nothing
  return (String(name[1:i-1]), String(name[i+1:end]))
end

"Schema mounted at a mount point with content `v`, as (format, version) strings; nothing if not named."
function mountedSchema(spec, v::AbstractDict)
  isempty(spec.embed) || return splitSchemaName(spec.embed)
  pr = profileOf(v)
  return pr === nothing ? nothing : ("mmr-profile-" * pr[1], pr[2])
end

# Splits a mount point's content into the nodes the outer schema declares and the mounted schema's.
isOuterNode(s, path, key) = nodeFor(s, childPath(path, String(key))) !== nothing

function walkMount(s, spec, v, path, ctx)
  out = walkTree(s, Dict(k => x for (k, x) in v if isOuterNode(s, path, k)), path, ctx)
  inner = Dict{String,Any}(String(k) => x for (k, x) in v if !isOuterNode(s, path, k))
  m = mountedSchema(spec, v)
  ms = m === nothing ? nothing : ctx.schemas(m...)
  if ms === nothing
    isempty(inner) || push!(ctx.unknown, m === nothing ? "$path (no profile named)" : "$path ($(m[1]) $(m[2]))")
    merge!(out, inner)
    return out
  end
  ctx.used === nothing || push!(ctx.used, m)
  sub, errs, unknown = checkTree(ms, inner; version = VersionNumber(m[2]), decode = ctx.decode,
                                 schemas = ctx.schemas, used = ctx.used)
  append!(ctx.errs, path .* errs)                 # paths of the mounted schema are relative to the mount point
  append!(ctx.unknown, path .* unknown)
  merge!(out, sub)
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
    haskey(out, String(k)) || any(c -> c.path == k, spec.columns) || (out[String(k)] = x)
  end
  isempty(spec.rows) || rows[] === nothing || bindDim!(s, dims, spec.rows, rows[], path, errs)
  # optional columns with a default fill the rows
  for c in spec.columns
    haskey(out, c.path) || c.default === nothing || rows[] === nothing ||
      (out[c.path] = columnDefault(c, rows[]))
  end
  return out
end

"The schema of that format and version bundled with this package (`schemas/<format>-<major.minor>.toml`), or nothing."
function bundledSchema(format::AbstractString, version::AbstractString)
  v = tryparse(VersionNumber, version)
  v === nothing && return nothing
  path = schemaPath(format, "$(v.major).$(v.minor)")
  isfile(path) || return nothing
  ms = loadSchema(path)
  return ms.format == format ? ms : nothing
end
