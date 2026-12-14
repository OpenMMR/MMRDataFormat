
# Human-readable specification of a schema, as Markdown: one section per group with a table of its
# members, one table per table node with its columns.

"""
    schemaMarkdown(schema) -> String

The specification of `schema` as Markdown: its documentation, the dimensions, and per group a table of
its attributes, datasets, tables and subgroups (name, type, shape, required or default, description).
Generated, not edited: `schema/<format>-<version>.md` of the MMRDataFormat repository is its output.
"""
function schemaMarkdown(s::FileSchema)
  d = TOML.parse(s.text)
  io = IOBuffer()
  title = get(d, "title", s.format)
  println(io, "# $title, version $(s.version)\n")
  println(io, "Format `$(s.format)`, version $(s.version), schema language `$SCHEMA_LANGUAGE`. ",
          "Generated from the schema; do not edit.\n")
  haskey(d, "doc") && println(io, strip(d["doc"]), "\n")
  if !isempty(s.dimensions)
    println(io, "## Dimensions\n")
    println(io, "| Name | Meaning | Bound within |\n|---|---|---|")
    for k in sort!(collect(keys(s.dimensions)))
      dim = s.dimensions[k]
      println(io, "| `$k` | ", cell(dim.doc), " | ", dim.scope == "/" ? "the whole file" : "`$(dim.scope)`", " |")
    end
    println(io)
  end
  groups = ["/"; [n.path for n in s.nodes if n.kind === :group]]
  for g in groups
    members = filter(n -> n.path != g && parentOf(n.path) == g, s.nodes)
    spec = g == "/" ? nothing : nodeFor(s, g)
    isempty(members) && spec === nothing && continue
    println(io, "## `$g`\n")
    spec === nothing || isempty(spec.doc) || println(io, strip(spec.doc), "\n")
    spec === nothing || spec.required || println(io, "*Optional", sinceText(s, spec), ".*\n")
    spec !== nothing && spec.profile &&
      println(io, "*Profile mount point: the rest of its content is defined by the profile schema named by its ",
              "attributes `@profile` and `@profileVersion`.*\n")
    spec !== nothing && !isempty(spec.embed) &&
      println(io, "*Mount point: the rest of its content is a `$(splitSchemaName(spec.embed)[1])` ",
              "$(splitSchemaName(spec.embed)[2]) tree, its paths relative to this group.*\n")
    isempty(members) && continue
    println(io, "| Name | Kind | Type | Shape | Required | Description |\n|---|---|---|---|---|---|")
    for n in members
      println(io, "| `", memberName(n.path), "` | ", n.kind, " | ", typeText(n), " | ", shapeText(n), " | ",
              requiredText(n), sinceText(s, n), " | ", cell(n.doc), " |")
    end
    println(io)
    for t in filter(n -> n.kind === :table, members)
      println(io, "### Table `$(t.path)`\n")
      println(io, "One dataset per column, all with the same number of rows R (the last dimension)",
              isempty(t.rows) ? "" : "; R is the dimension `$(t.rows)`", ".\n")
      println(io, "| Column | Type | Shape | Required | Description |\n|---|---|---|---|---|")
      for c in t.columns
        println(io, "| `", c.path, "` | ", typeText(c), " | ", shapeText(c; rows = true), " | ",
                requiredText(c), sinceText(s, c), " | ", cell(c.doc), " |")
      end
      println(io)
    end
  end
  return String(take!(io))
end

# The group a node belongs to ("/" for the root's members).
function parentOf(path)
  p, _ = splitPath(path)
  return isempty(p) ? "/" : p
end
memberName(path) = splitPath(path)[2]

cell(text) = replace(strip(replace(text, r"\s*\n\s*" => " ")), "|" => "\\|")

function typeText(n::NodeSpec)
  n.kind in (:group, :table) && return ""
  t = isempty(n.enum) ? join(("`$d`" for d in n.dtypes), " or ") : (n.open ? "one of (or other): " : "one of: ") * join(("`$e`" for e in n.enum), ", ")
  isempty(n.unit) || (t *= " in $(n.unit)")
  return t
end

function shapeText(n::NodeSpec; rows = false)
  n.kind in (:group, :table) && return ""
  shape = rows ? [n.shape; "R"] : n.shape
  return isempty(shape) ? "scalar" : "[" * join(shape, ", ") * "]"
end

function requiredText(n::NodeSpec)
  n.default !== nothing && return "no, default " * defaultText(n.default)
  return n.required ? "yes" : "no"
end
defaultText(x::AbstractString) = isempty(x) ? "empty" : "`\"$x\"`"
defaultText(x::AbstractFloat) = isnan(x) ? "NaN" : isinf(x) ? (x > 0 ? "Inf" : "−Inf") : "`$x`"
defaultText(x::AbstractVector) = all(e -> e isa AbstractFloat && isnan(e), x) ? "NaN (all entries)" : "`$(x)`"
defaultText(x) = "`$(x)`"

sinceText(s::FileSchema, n::NodeSpec) = n.since == VersionNumber(s.version.major, s.version.minor) ? "" : " (since $(n.since))"
