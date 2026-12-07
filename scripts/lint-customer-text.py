#!/usr/bin/env python3
"""Lint the text customers read: every flow's and suite's `description:` and
`detail:` (and a suite step's `description:`). Also fail on a third-party core
name anywhere in a flow or suite file, comments included: the repository is
public and its comments are read too.

Runik Control shows `description:` in its lists and drawer titles and
`detail:` as the drawer's "About". Those two fields are for the reader: what
the flow does and what it checks. Working notes (requirement and issue ids,
file names, lab hosts, plan phases, which third-party core did what) belong in
a YAML comment, which Runik Control keeps under a collapsed "Author notes".

Usage: scripts/lint-customer-text.py [DIR]   (default: the repository root)
Exit status: 0 clean, 1 a field breaks a rule, 2 a file does not parse.
Needs PyYAML.
"""
import os
import re
import sys

import yaml

# (what it is, pattern). Matched against the field's parsed value.
RULES = [
    ("a requirement or ticket id",
     re.compile(r"\b(?!(?:SHA|AES|HMAC|NIA|NEA|EIA|EEA|UTF|ISO|RFC|IEEE)-)"
                r"[A-Z][A-Z0-9]{1,9}(?:-[A-Z0-9]+)*-\d{2,}\b")),
    ("an issue number", re.compile(r"(?:^|[\s(])#\d{3,}\b|\b[\w.-]+#\d+\b")),
    ("a file name", re.compile(r"\b[\w-]+\.(?:go|ya?ml|sh|py|json|md|tmpl|toml)\b", re.I)),
    ("a source-tree path",
     re.compile(r"\b(?:scripts|config|configs|deploy|docs|runik|cmd|internal|template)/[\w.-]")),
    ("a URL", re.compile(r"\bhttps?://", re.I)),
    ("an IP address", re.compile(r"(?<![§.\d])\b\d{1,3}(?:\.\d{1,3}){3}\b(?!\.\d)")),
    ("a third-party core or simulator name",
     re.compile(r"open5gs|free5gc|tinycore|openairinterface|\boai\b|\bmagma\b|srsran|ueransim", re.I)),
    ("a to-do marker", re.compile(r"\b(?:todo|fixme|xxx|hack|workaround)\b", re.I)),
    ("a plan phase",
     re.compile(r"\bphase\s+\d+\s*(?:/\s*\d+|of\b)|\bphase\s+\d+\s+smoke\b", re.I)),
    ("a lab reference", re.compile(r"\blab\b", re.I)),
]

# Checked against the raw text of every flow and suite file, comments included.
# tinycore is not listed: it is our own core.
CORE_NAME = re.compile(r"open5gs|free5gc|openairinterface|\boai\b|ueransim|srsran|\bmagma\b", re.I)

FIELDS = ("description", "detail")
FIX = ("description: and detail: are shown to customers in Runik Control. "
       "Say what the flow does and checks; move internal context to a YAML comment above the field.")
CORE_FIX = "A flow or suite file names a third-party core: describe the flow and the spec; do not name a core."


def template_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for f in sorted(filenames):
            if f.endswith((".yaml", ".yml", ".yaml.tmpl")):
                yield os.path.join(dirpath, f)


def fields(doc):
    """(label, top-level key, value) of every customer-visible field."""
    for k in FIELDS:
        if isinstance(doc.get(k), str):
            yield k, k, doc[k]
    for i, step in enumerate(doc.get("steps") or []):
        if isinstance(step, dict) and isinstance(step.get("description"), str):
            yield f"steps[{i}].description", None, step["description"]


def line_of(lines, key):
    for n, l in enumerate(lines, 1):
        if l.startswith(key + ":"):
            return n
    return 0


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
    problems, core_names, broken, checked = [], [], [], 0
    for path in template_files(root):
        rel = os.path.relpath(path, root)
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        try:
            docs = [d for d in yaml.safe_load_all(raw) if isinstance(d, dict)]
        except yaml.YAMLError as e:
            broken.append(f"{rel}: does not parse: {e}")
            continue
        lines = raw.split("\n")
        if any(doc.get("kind") in ("flow", "suite") for doc in docs):
            for n, l in enumerate(lines, 1):
                for m in CORE_NAME.finditer(l):
                    core_names.append(f'{rel}:{n}: names a third-party core: "{m.group(0)}"')
        for doc in docs:
            if doc.get("kind") not in ("flow", "suite"):
                continue
            for label, key, value in fields(doc):
                checked += 1
                n = line_of(lines, key) if key else 0
                where = f"{rel}:{n}" if n else rel
                for what, rx in RULES:
                    m = rx.search(value)
                    if m:
                        problems.append(f'{where}: {label} carries {what}: "{m.group(0).strip()}"')
        # A plain (unquoted) one-line value is cut at " #": the rest is a YAML
        # comment, so the reader sees half a sentence ("... cause").
        for n, l in enumerate(lines, 1):
            m = re.match(r"(description|detail): (?![\"'|>])(.*)$", l)
            if m and " #" in m.group(2):
                problems.append(f'{rel}:{n}: {m.group(1)} is cut short at " #" '
                                f'(YAML reads the rest as a comment): quote the value')
    for b in broken:
        print(b, file=sys.stderr)
    for p in problems:
        print(p, file=sys.stderr)
    if problems:
        print(f"\n{len(problems)} problem(s). {FIX}", file=sys.stderr)
    for p in core_names:
        print(p, file=sys.stderr)
    if core_names:
        print(f"\n{len(core_names)} problem(s). {CORE_FIX}", file=sys.stderr)
    if broken:
        return 2
    if problems or core_names:
        return 1
    print(f"lint-customer-text: {checked} description/detail fields clean, no third-party core named")
    return 0


if __name__ == "__main__":
    sys.exit(main())
