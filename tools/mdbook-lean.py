#!/usr/bin/env python3
"""mdbook-lean — resolve `{{#lean Name}}` to a link to the Lean source, at build time.

An mdbook preprocessor. In any chapter, write

    {{#lean chip_realises_isa}}
    {{#lean EndToEnd.iface_L2_timing}}     # qualify to disambiguate
    {{#lean trace_refines|the temporal lift}}   # custom link text after |

and it is replaced by a Markdown link to the declaration's line on GitHub. The
line is found by scanning the `.lean` tree on every build, so it stays correct as
the sources move — the whole point of resolving at build time rather than pinning
line numbers by hand. An unresolved name renders as plain code and prints a
warning to stderr (visible in the build log), so a typo never silently ships a
dead link but also never fails the build.

Config (book.toml):

    [preprocessor.lean]
    command   = "python3 tools/mdbook-lean.py"
    repo      = "https://github.com/digama0/thinking-sand"   # default
    branch    = "master"                                      # default
    lean-root = "lean"                                        # default, relative to book root
"""
import json
import os
import re
import sys

DECL = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*"
    r"(?:(?:noncomputable|private|protected|partial|unsafe|scoped|local)\s+)*"
    r"(?:theorem|lemma|def|abbrev|axiom|structure|inductive|class|instance|opaque|example)\s+"
    r"([A-Za-z_][A-Za-z0-9_'.]*)"
)
NS = re.compile(r"^\s*namespace\s+([A-Za-z_][A-Za-z0-9_'.]*)")
ENDNS = re.compile(r"^\s*end\s+([A-Za-z_][A-Za-z0-9_'.]*)\s*$")
MACRO = re.compile(r"\{\{#lean\s+([^}]+?)\s*\}\}")


def build_index(scan_dir, root):
    """List every declaration in the .lean tree as {name, fqn, rel, line}."""
    entries = []
    for dirpath, _dirs, files in os.walk(scan_dir):
        for fn in sorted(files):
            if not fn.endswith(".lean"):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, root)
            ns = []
            try:
                with open(path, encoding="utf-8") as f:
                    lines = f.readlines()
            except OSError:
                continue
            for i, line in enumerate(lines, 1):
                m = NS.match(line)
                if m:
                    ns.append(m.group(1))
                    continue
                m = ENDNS.match(line)
                if m:
                    if ns and ns[-1].split(".")[-1] == m.group(1).split(".")[-1]:
                        ns.pop()
                    continue
                m = DECL.match(line)
                if m:
                    name = m.group(1)
                    fqn = ".".join(ns + [name]) if ns else name
                    entries.append({"name": name, "fqn": fqn, "rel": rel, "line": i})
    return entries


def resolve(entries, query):
    """Best matches for a possibly-qualified name; exact fqn beats a suffix match."""
    exact = [e for e in entries if e["fqn"] == query]
    if exact:
        return exact
    suf = "." + query
    hits = [
        e for e in entries
        if e["name"] == query or e["fqn"].endswith(suf) or e["name"].endswith(suf)
    ]
    seen, out = set(), []
    for e in hits:
        key = (e["rel"], e["line"])
        if key not in seen:
            seen.add(key)
            out.append(e)
    return out


def make_replacer(entries, repo, branch):
    def repl(m):
        body = m.group(1).strip()
        name, _, text = body.partition("|")
        name, text = name.strip(), text.strip()
        hits = resolve(entries, name)
        disp = text or f"`{name.split('.')[-1]}`"
        if len(hits) != 1:
            why = "not found" if not hits else f"ambiguous ({len(hits)} matches — qualify it)"
            sys.stderr.write(f"[mdbook-lean] {name}: {why}\n")
            return disp if text else f"`{name.split('.')[-1]}`"
        e = hits[0]
        url = f"{repo}/blob/{branch}/{e['rel']}#L{e['line']}"
        return f"[{disp}]({url})"
    return repl


def walk(section, repl):
    # A BookItem is {"Chapter": {...}}, {"PartTitle": "..."}, or the bare string
    # "Separator" — only Chapters carry content.
    if not isinstance(section, dict):
        return
    ch = section.get("Chapter")
    if not ch:
        return
    if ch.get("content"):
        ch["content"] = MACRO.sub(repl, ch["content"])
    for sub in ch.get("sub_items", []):
        walk(sub, repl)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "supports":
        sys.exit(0)  # every renderer: the links are plain Markdown
    context, book = json.load(sys.stdin)
    cfg = context.get("config", {}).get("preprocessor", {}).get("lean", {})
    repo = cfg.get("repo", "https://github.com/digama0/thinking-sand").rstrip("/")
    branch = cfg.get("branch", "master")
    lean_root = cfg.get("lean-root", "lean")
    root = context.get("root", ".")
    entries = build_index(os.path.join(root, lean_root), root)
    repl = make_replacer(entries, repo, branch)
    for section in book.get("sections", []):
        walk(section, repl)
    json.dump(book, sys.stdout)


if __name__ == "__main__":
    main()
