"""Check the Renascitur vault's structure: components, links, and that connections run both ways.

    python scripts/check_vault.py            # full report
    python scripts/check_vault.py --summary  # counts only
    python scripts/check_vault.py --only "Geography/Pyrosia"   # findings for paths containing this
    python scripts/check_vault.py --github   # in GitHub Actions: annotations, job summary, and
                                             # fail only on errors (unwritten body links are warnings)

Stdlib only. Rules live in the tables below: edit them when a template gains a linking field.
"""
from __future__ import annotations
import argparse, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TEMPLATES = os.path.join(ROOT, "templates")
SKIP_DIRS = {".obsidian", ".smart-connections", ".trash"}

# field -> components its links may point at (a field missing here is not checked)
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
    "rival_factions": {"faction", "organisation", "house", "cosmic-force", "deity"},
    "race": {"race"},
    "worships": {"deity"},
    "practised_in": {"settlement", "region"},
    "told_in": {"settlement", "region"},
    "seen_in": {"settlement", "region"},
    "owner": {"character", "faction", "house", "organisation"},
    "maker": {"character", "faction", "house", "organisation"},
    "bearers": {"character", "faction", "house", "organisation"},
    "sought_by": {"character", "faction", "house", "organisation"},
    "found_with": {"item", "artifact"},
    "seen_at": {"event"},
    "ruined_in": {"event"},
    "marked_by": {"event"},
    "caused_by": {"event"},
    "caused": {"event"},
    "built_in": {"era"},
    "monsters": {"monster"},
    "reward": {"item"},
    "lost_in": {"event", "landmark", "settlement", "region"},
    "made_at": {"settlement", "landmark", "region"},
    "profession": {"profession", "tradition"},
    "professions": {"profession", "tradition"},
    "craft": {"tradition"},
    "form_of": {"profession"},
    "forms": {"profession"},
    "traditions": {"tradition"},
    "culture": {"culture", "faction"},
    "cultures": {"culture"},
    "serves": {"faction", "house", "organisation"},
    "supplied_by": {"settlement"},
    "paired_with": {"celestial"},
    "seen_from": {"realm"},
    "titles": {"title"},
    "holders": {"character"},
    "current_holder": {"character"},
    "held_within": {"faction", "race", "organisation", "house"},
    "part_of": {"cosmic-force"},
    "members": {"cosmic-force"},
    "realm": {"realm"},
    "parent_realm": {"realm"},
    "connected_to": {"realm"},
    "origin-plane": {"realm"},
    "inhabited_by": {"race", "culture", "faction"},
    "populated_by": {"race", "culture"},
    "role_of": {"settlement", "faction", "house", "organisation", "region"},
    "spouse": {"character"},
    "parents": {"character"},
    "children": {"character"},
    "friends": {"character"},
    "rivals": {"character"},
    "aim_about": {"character", "settlement", "landmark", "faction", "house", "organisation", "item", "artifact"},
    "blocked_by": {"character"},
    "blocks": {"character"},
}

# (child component, child field, parent component, parent list field): a child naming a parent
# should be listed by that parent, and a parent listing a child should be named back by it.
TWO_WAY = [
    ("settlement", "province", "region", "settlements"),
    ("region", "continent", "continent", "provinces"),
    ("settlement", "continent", "continent", "cities"),
    ("range", "continent", "continent", "mountains"),
    ("waterway", "continent", "continent", "rivers"),
    ("feature", "continent", "continent", "features"),
    ("feature", "province", "region", "features"),
    ("cosmic-force", "part_of", "cosmic-force", "members"),
    ("profession", "cultures", "culture", "professions"),
    ("tradition", "professions", "profession", "traditions"),
    ("profession", "form_of", "profession", "forms"),
    ("character", "titles", "title", "holders"),
    ("celestial", "paired_with", "celestial", "paired_with"),
    ("character", "spouse", "character", "spouse"),
    ("character", "parents", "character", "children"),
    ("character", "friends", "character", "friends"),
    ("character", "rivals", "character", "rivals"),
    ("character", "blocked_by", "character", "blocks"),
]

# The display part may start "\|": how a link is written inside a table row.
LINK = re.compile(r"!?\[\[([^\[\]|#^\\]*)(?:[#^][^\[\]|\\]*)?(?:\\?\|[^\[\]]*)?\]\]")
CURLY = re.compile("[\u2018\u2019\u201c\u201d]")
# Kinds that fail the GitHub check. Everything else is reported as a warning: a body link to a note
# that isn't written yet is a to-do, not a mistake.
WARNINGS = {"broken link (body)"}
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


def components(raw):
    """`[a, b]`, a block list, or a single name."""
    raw = (raw or "").strip()
    if raw.startswith("["):
        items = raw.strip("[]").split(",")
    else:
        items = [l.strip().lstrip("-") for l in raw.split("\n")]
    return [scalar(i.strip()) for i in items if scalar(i.strip())]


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
        self.components = components(self.meta.get("components", ""))


def load():
    notes = []
    for r, dirs, files in os.walk(DOCS):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".md"):
                notes.append(Note(os.path.join(r, f)))
    return notes


def known_components():
    types = set()
    for f in os.listdir(TEMPLATES):
        if f.endswith(".md"):
            fm, _ = split(read(os.path.join(TEMPLATES, f)))
            types.update(components(parse(fm or "").get("components", "")))
    return types | {"index"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--github", action="store_true",
                    help="GitHub Actions output; exit 1 only for errors, not for warnings")
    args = ap.parse_args()

    notes = load()
    known = known_components()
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
        if CURLY.search(n.stem):
            add("file name", n, "use straight apostrophes and quotes in note names")
        if not n.components:
            add("no components", n, "no frontmatter" if not n.has_fm else "frontmatter has no components:")
        for c in n.components:
            if c not in known:
                add("unknown component", n, c)
        seen = set()
        for field, raw in n.meta.items():
            for t in links(raw):
                target = resolve(t)
                if target is None:
                    add("broken link (frontmatter)", n, f"{field}: [[{t}]]")
                elif (target != "file" and field in FIELD_TARGETS and target.components
                      and not FIELD_TARGETS[field] & set(target.components)):
                    add("wrong target", n, f"{field}: [[{t}]] is {'+'.join(target.components)}, expected {'/'.join(sorted(FIELD_TARGETS[field]))}")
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
            if ctype not in c.components:
                continue
            for p in linked(c, cfield):
                if ptype in p.components and c not in linked(p, pfield):
                    add("one-way link", c, f"{cfield}: [[{p.stem}]] but {p.stem} doesn't list it in {pfield}")
        for p in notes:
            if ptype not in p.components:
                continue
            for c in linked(p, pfield):
                if ctype in c.components and p not in linked(c, cfield):
                    add("one-way link", p, f"{pfield} lists [[{c.stem}]] but its {cfield} isn't [[{p.stem}]]")

    order = ["file name", "no components", "unknown component", "duplicate name", "wrong target", "one-way link",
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
    typed = sum(1 for n in notes if n.components)
    print(f"\n{len(notes)} notes, {typed} with components, {total} findings")
    if args.github:
        return github_report(findings, order, len(notes), typed)
    return 1 if total else 0


def github_report(findings, order, count, typed):
    """Annotations on the changed files, a table in the job summary, and the exit code."""
    def esc(s):
        return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    errors = warnings = 0
    for kind in order:
        level = "warning" if kind in WARNINGS else "error"
        for rel, msg in sorted(findings.get(kind, [])):
            print(f"::{level} file=docs/{esc(rel)},title={esc(kind)}::{esc(msg)}")
            if level == "error":
                errors += 1
            else:
                warnings += 1
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"## Vault check\n\n{count} notes, {typed} with components: "
                    f"**{errors} errors**, {warnings} warnings.\n\n| Finding | Count | Fails the check |\n|---|---|---|\n")
            for kind in order:
                if findings.get(kind):
                    f.write(f"| {kind} | {len(findings[kind])} | {'no' if kind in WARNINGS else 'yes'} |\n")
            for kind in order:
                items = sorted(findings.get(kind, []))
                if items:
                    f.write(f"\n<details><summary>{kind} ({len(items)})</summary>\n\n")
                    f.writelines("- `%s`: %s\n" % (rel, msg.replace("|", "\\|")) for rel, msg in items)
                    f.write("\n</details>\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
