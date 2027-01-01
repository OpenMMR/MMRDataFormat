"""Command line: python -m mmrdataformat validate FILE... [--schema SCHEMA.toml] | tree FILE"""
import argparse
import sys

from .read import read, validate
from .schema import load_schema


def _print_tree(node, indent=0):
    for k, v in sorted(node.items()):
        pad = "  " * indent
        if isinstance(v, dict) and not k.startswith("@"):
            print(f"{pad}{k}/")
            _print_tree(v, indent + 1)
        else:
            shape = getattr(v, "shape", None)
            desc = f"array {shape} {v.dtype}" if shape else repr(v)[:70]
            print(f"{pad}{k}: {desc}")


def _format(path):
    import h5py
    with h5py.File(path, "r") as f:
        v = f.attrs.get("format", "")
    return v.decode() if isinstance(v, bytes) else str(v)


def main(argv=None):
    p = argparse.ArgumentParser(prog="mmrdataformat")
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="check files against their embedded schema or a given one")
    v.add_argument("files", nargs="+")
    v.add_argument("--schema", help="schema TOML to check against instead of the embedded one")
    t = sub.add_parser("tree", help="print the content of a file")
    t.add_argument("file")
    a = p.parse_args(argv)
    if a.cmd == "tree":
        _print_tree(read(a.file).tree)
        return 0
    schema = load_schema(a.schema) if a.schema else None
    bad = 0
    for f in a.files:
        if _format(f) == "mmr-fieldsystem":
            from .fieldsystem import read_fieldsystem
            problems = read_fieldsystem(f, strict=False)[1]
        else:
            problems = validate(f, schema)
        print(f"{f}: {'valid' if not problems else f'{len(problems)} problem(s)'}")
        for pr in problems:
            print(f"  {pr}")
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
