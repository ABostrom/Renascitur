"""Check the Renascitur vault's structure: types, links, and that connections run both ways.

    python scripts/check_vault.py            # full report
    python scripts/check_vault.py --summary  # counts only
    python scripts/check_vault.py --only "Geography/Pyrosia"   # findings for paths containing this

Stdlib only. Rules live in the tables below: edit them when a template gains a linking field.
"""
from __future__ import annotations
import argparse, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TEMPLATES = os.path.join(ROOT, "templates")
SKIP_DIRS = {".obsidian", ".smart-connections", ".trash"}

# field -> types its links may point at (a field missing here is not type-checked)
FIELD_TARGETS = {
    "continent": {"continent"},
    "province": {"region"},
    "inside": {"settlement", "landmark", "feature"},
    "settlements": {"settlement"},
    "provinces": {"region"},
    "cities": {"settlement"},
    "mountains": {"range"},
    "rivers": {"waterway"},
    "features": {"feature"},
    "controlled_by": {"faction", "house", "organisation", "character"},
    "leadership": {"character"},
    "overseer": {"character"},
    "enclave_of": {"faction"},
    "houses": {"house"},
    "seats_of_power": {"settlement", "landmark"},
    "society": {"faction", "culture"},
    "affiliation": {"faction", "house", "organisation"},
    "parent_faction": {"faction", "organisation"},
    "allied_factions": {"faction", "organisation", "house"},
    "rival_factions": {"faction", "organisation", "house"},
    "race": {"race"},
    "inhabited_by": {"race", "culture", "faction"},
    "populated_by": {"race", "culture"},
}

# (child type, child field, parent type, parent list field): a child naming a parent should be
# listed by that parent, and a parent listing a child should be named back by it.
TWO_WAY = [
    ("settlement", "province", "region", "settlements"),
    ("region", "continent", "continent", "provinces"),
    ("settlement", "continent", "continent", "cities"),
    ("range", "continent", "continent", "mountains"),
    ("waterway", "continent", "continent", "rivers"),
    ("feature", "continent", "continent", "features"),
    ("feature", "province", "region", "features"),
]

LINK = re.compile(r"!?\[\[([^\[\]|#^]*)(?:[#^][^\[\]|]*)?(?:\|[^\[\]]*)?\]\]")
KEY = re.compile(r"^([A-Za-z_][\w -]*?):(.*)$")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().replace("\r\n", "\n")


def split(text):
    if text.startswith("---\n"):
        end = text.find("\n---", 3)
        if end > 0:
            return text[4:end], text[end + 4:]
    return None, text


def parse(fm):
    """key -> raw value text (scalars and lists both kept as text; links are pulled out later)."""
    out, key = {}, None
    for line in fm.split("\n"):
        m = KEY.match(line)
        if m and not line[:1].isspace() and not line.startswith("-"):
            key = m.group(1).strip()
            out[key] = m.group(2).strip()
        elif key is not None:
            out[key] += "\n" + line
    return out


def scalar(v):
    v = (v or "").strip()
    if v[:1] in "'\"" and v[-1:] == v[:1]:
        v = v[1:-1]
    return v


def links(text):
    return [m.group(1).strip() for m in LINK.finditer(text or "") if m.group(1).strip()]


class Note:
    def __init__(self, path):
        self.path = path
        self.rel = os.path.relpath(path, DOCS).replace(os.sep, "/")
        self.stem = os.path.splitext(os.path.basename(path))[0]
        text = read(path)
        fm, self.body = split(text)
        self.has_fm = fm is not None
        self.meta = parse(fm) if fm else {}
        self.type = scalar(self.meta.get("type", "")) or None


def load():
    notes = []
    for r, dirs, files in os.walk(DOCS):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".md"):
                notes.append(Note(os.path.join(r, f)))
    return notes


def known_types():
    types = set()
    for f in os.listdir(TEMPLATES):
        if f.endswith(".md"):
            fm, _ = split(read(os.path.join(TEMPLATES, f)))
            t = scalar(parse(fm or "").get("type", ""))
            if t:
                types.add(t)
    return types | {"index"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    notes = load()
    types = known_types()
    by_stem = defaultdict(list)
    for n in notes:
        by_stem[n.stem.lower()].append(n)
    files = set()  # attachments resolve anywhere in the vault (images/ sits beside docs/)
    for r, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") and d not in ("node_modules", "__pycache__")]
        files.update(f.lower() for f in fs)

    def resolve(target):
        t = target.replace("\\", "/")
        if os.path.splitext(t)[1].lower() not in ("", ".md") and "." in os.path.basename(t):
            return "file" if os.path.basename(t).lower() in files else None
        hits = by_stem.get(os.path.basename(t).removesuffix(".md").lower(), [])
        if "/" in t:
            hits = [h for h in hits if h.rel.lower().removesuffix(".md").endswith(t.lower().removesuffix(".md"))]
        return hits[0] if hits else None

    findings = defaultdict(list)  # kind -> [(rel, message)]

    def add(kind, note, msg):
        findings[kind].append((note.rel, msg))

    for stem, group in by_stem.items():
        if len(group) > 1:
            for n in group:
                add("duplicate name", n, "also at " + ", ".join(g.rel for g in group if g is not n))

    for n in notes:
        if not n.type:
            add("untyped", n, "no frontmatter" if not n.has_fm else "frontmatter has no type:")
        elif n.type not in types:
            add("unknown type", n, f"type: {n.type}")
        seen = set()
        for field, raw in n.meta.items():
            for t in links(raw):
                target = resolve(t)
                if target is None:
                    add("broken link (frontmatter)", n, f"{field}: [[{t}]]")
                elif target != "file" and field in FIELD_TARGETS and target.type and target.type not in FIELD_TARGETS[field]:
                    add("wrong target type", n, f"{field}: [[{t}]] is a {target.type}, expected {'/'.join(sorted(FIELD_TARGETS[field]))}")
        for t in links(n.body):
            if t.lower() in seen:
                continue
            seen.add(t.lower())
            if resolve(t) is None:
                add("broken link (body)", n, f"[[{t}]]")

    def linked(note, field):
        out = []
        for t in links(note.meta.get(field, "")):
            r = resolve(t)
            if isinstance(r, Note):
                out.append(r)
        return out

    for ctype, cfield, ptype, pfield in TWO_WAY:
        for c in notes:
            if c.type != ctype:
                continue
            for p in linked(c, cfield):
                if p.type == ptype and c not in linked(p, pfield):
                    add("one-way link", c, f"{cfield}: [[{p.stem}]] but {p.stem} doesn't list it in {pfield}")
        for p in notes:
            if p.type != ptype:
                continue
            for c in linked(p, pfield):
                if c.type == ctype and p not in linked(c, cfield):
                    add("one-way link", p, f"{pfield} lists [[{c.stem}]] but its {cfield} isn't [[{p.stem}]]")

    order = ["untyped", "unknown type", "duplicate name", "wrong target type", "one-way link",
             "broken link (frontmatter)", "broken link (body)"]
    total = 0
    for kind in order:
        items = sorted(i for i in findings.get(kind, []) if args.only in i[0])
        total += len(items)
        if not items:
            continue
        print(f"\n## {kind} ({len(items)})")
        if args.summary:
            continue
        for rel, msg in items:
            print(f"- {rel}: {msg}")
    typed = sum(1 for n in notes if n.type)
    print(f"\n{len(notes)} notes, {typed} typed, {total} findings")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
