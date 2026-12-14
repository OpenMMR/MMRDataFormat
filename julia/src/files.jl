# ---------------------------------------------------------------- HDF5

# Everything below g as a plain tree: groups as Dicts with their attributes under "@name", datasets as read.
function rawTree(g)
  d = Dict{String,Any}()
  for (k, v) in HDF5.attrs(g); d["@" * k] = v; end
  for k in keys(g)
    obj = g[k]
    d[k] = obj isa HDF5.Group ? rawTree(obj) : read(obj)
  end
  return d
end

# Strings are stored with variable length (UTF-8), as HDF5.jl does for arrays of strings; a fixed length
# would give every length its own type when reading.
function putValue!(g, key, x::AbstractString)
  dt = HDF5.datatype(String)
  ds = HDF5.create_dataset(g, key, dt, HDF5.dataspace(()))
  buf = Base.cconvert(Cstring, x)
  GC.@preserve buf HDF5.API.h5d_write(ds, dt, HDF5.API.H5S_ALL, HDF5.API.H5S_ALL, ds.xfer, Ref(Base.unsafe_convert(Cstring, buf)))
  close(ds); close(dt)
end
putValue!(g, key, x) = (g[key] = x)
function putAttribute!(g, key, x::AbstractString)
  dt = HDF5.datatype(String)
  a = HDF5.create_attribute(g, key, dt, HDF5.dataspace(()))
  HDF5.write_attribute(a, dt, x)
  close(a); close(dt)
end
putAttribute!(g, key, x) = (HDF5.attributes(g)[key] = x)

# Writes one node; below a mount point the mounted schema (paths relative to the mount) encodes the values.
function writeNode(g, s::FileSchema, key, x, path, schemas)
  spec = nodeFor(s, path)
  if startswith(key, "@")
    putAttribute!(g, key[2:end], spec === nothing ? x : encodeValue(spec, x, path))
  elseif spec !== nothing && spec.kind === :table
    h = HDF5.create_group(g, key)
    for (k, v) in sort!(collect(x); by = first)
      i = findfirst(c -> c.path == k, spec.columns)
      h[String(k)] = i === nothing ? v : encodeValue(spec.columns[i], v, path * "/" * String(k))
    end
  elseif x isa AbstractDict && !(spec !== nothing && spec.dtype == "toml")
    h = HDF5.create_group(g, key)
    m = spec !== nothing && isMount(spec) ? mountedSchema(spec, x) : nothing
    ms = m === nothing ? nothing : schemas(m...)
    for (k, v) in sort!(collect(x); by = first)
      k = String(k)
      if ms === nothing || isOuterNode(s, path, k)
        writeNode(h, s, k, v, childPath(path, k), schemas)
      else
        writeNode(h, ms, k, v, childPath("", k), schemas)
      end
    end
  elseif spec === nothing || spec.kind === :group
    putValue!(g, key, x isa AbstractArray{Bool} ? collect(UInt8, x) : x)
  else
    y = encodeValue(spec, x, path)
    if y isa AbstractArray && (!isempty(spec.chunk) || spec.deflate > 0)
      chunk = isempty(spec.chunk) ? collect(size(y)) :
              [something(tryparse(Int, c), size(y, i)) for (i, c) in enumerate(spec.chunk)]
      ds = HDF5.create_dataset(g, key, eltype(y), size(y); chunk = Tuple(max.(chunk, 1)),
                               (spec.deflate > 0 ? (deflate = spec.deflate,) : (;))...)
      write(ds, y)
    else
      putValue!(g, key, y)
    end
  end
end

"""
    writeSchemaFile(path, schema, tree; schemas = bundledSchema)

Write `tree` as an HDF5 file of `schema`'s format: the root attributes `format` and `version`, the
schema text as `/schema`, the text of every mounted schema used (profiles, embedded formats) as
`/subschemas/<format>-<version>`, and
every node of the tree. The tree is checked first; problems are an `ArgumentError` listing them. The file
is written next to `path` and renamed when complete.
"""
function writeSchemaFile(path::AbstractString, s::FileSchema, tree::AbstractDict; schemas = bundledSchema)
  used = Set{Tuple{String,String}}()
  _, errs, _ = checkTree(s, tree; schemas, used)
  isempty(errs) || throw(ArgumentError("$(s.format) $(s.version): " * join(errs, "; ")))
  tmp = path * ".part"
  try
    HDF5.h5open(tmp, "w") do f
      putAttribute!(f, "format", s.format)
      putAttribute!(f, "version", string(s.version))
      putValue!(f, "schema", s.text)
      if !isempty(used)
        g = HDF5.create_group(f, "subschemas")
        for (format, ver) in sort!(collect(used))
          putValue!(g, "$format-$ver", schemas(format, ver).text)
        end
      end
      for (k, v) in sort!(collect(tree); by = first)
        key = String(k)
        key in ("@format", "@version", "schema", "subschemas") && continue
        writeNode(f, s, key, v, "/" * key, schemas)
      end
    end
  catch
    rm(tmp; force = true)                       # no half-written file stays behind
    rethrow()
  end
  mv(tmp, path; force = true)
  return path
end

"The schema a file carries in its dataset `/schema`."
embeddedSchema(path::AbstractString) = FileSchema(HDF5.h5open(f -> read(f, "schema"), path, "r"))

# Mounted schemas a file carries in /subschemas, falling back to the bundled ones.
function fileSchemas(texts::AbstractDict)
  embedded = Dict{String,FileSchema}(String(k) => FileSchema(String(v)) for (k, v) in texts if v isa AbstractString)
  return (format, ver) -> get(() -> bundledSchema(format, ver), embedded, "$format-$ver")
end

"""
    readFile(path; schema = embeddedSchema(path), strict = true)
      -> (format, version, schema, tree, unknown, problems)

Read a file and check it against `schema`. The file's format must be the schema's and its version must have
the same major and minor number (0.3.x for a schema 0.3.y). Values are decoded and missing optional nodes get
their default; the content of mount points (profiles, embedded formats) is checked against the schemas the
file carries in `/subschemas` (or those bundled with this package). With `strict`, problems throw an `ArgumentError`.
"""
function readFile(path::AbstractString; schema::Union{Nothing,FileSchema} = nothing, strict::Bool = true)
  s = something(schema, embeddedSchema(path))
  raw, v = HDF5.h5open(path, "r") do f
    a = HDF5.attrs(f)
    fmt = haskey(a, "format") ? a["format"] : ""
    fmt == s.format || throw(ArgumentError("$path: format \"$fmt\", expected \"$(s.format)\""))
    v = VersionNumber(a["version"])
    (v.major, v.minor) == (s.version.major, s.version.minor) ||
      throw(ArgumentError("$path: version $v cannot be read with the schema $(s.version) (other major or minor)"))
    rawTree(f), v
  end
  schemas = fileSchemas(get(raw, "subschemas", Dict()))
  for k in ("@format", "@version", "schema", "subschemas"); delete!(raw, k); end
  tree, problems, unknown = checkTree(s, raw; version = v, decode = true, schemas)
  strict && !isempty(problems) && throw(ArgumentError("$path: " * join(problems, "; ")))
  return (format = s.format, version = v, schema = s, tree = tree, unknown = unknown, problems = problems)
end

"""
    readSchemaFile(path, schema) -> (tree, version, unknown)

[`readFile`](@ref) against `schema`, throwing on any problem.
"""
function readSchemaFile(path::AbstractString, s::FileSchema)
  r = readFile(path; schema = s)
  return (tree = r.tree, version = r.version, unknown = r.unknown)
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
