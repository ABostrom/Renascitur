"""Magic items from Aaron's books, out of a copy of 5etools' data.

    python scripts/magic_items.py --from "C:/5etools"           # the rules, as notes on this PC only
    python scripts/magic_items.py --from "C:/5etools" --lists   # the generators' lists as well

`--from` is a 5etools folder (or its `data` folder). Two things come out of it:

- The rules of every item, one note each, in `docs/Rulebooks/Items/`. Git ignores that folder and the notes
  say `publish: false`, so the text stays on this PC. An item's `rules` names its note, and the
  Inventory panel makes that a link.
- With `--lists`: names, rarities, books and pages only, in `.lorewright/lists/`, for the generators. Those
  are in the repo. An item printed again in a newer book is listed once, from the newer one.

Run it again whenever the copy of 5etools is newer. Only notes it wrote itself are replaced. Stdlib only.
"""
from __future__ import annotations
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = os.path.join(ROOT, ".lorewright", "lists")
NOTES = os.path.join(ROOT, "docs", "Rulebooks", "Items")
RARITIES = ["common", "uncommon", "rare", "very rare", "legendary", "artifact"]
# Books to leave out, by 5etools' short name for them: {"WoW"}.
SKIP_BOOKS: set[str] = set()
MARK = "made_by: scripts/magic_items.py"

# 5etools' item types, as a word. A weapon or armour says which it is by its base item.
KINDS = {"P": "potion", "SC": "scroll", "RG": "ring", "WD": "wand", "RD": "rod", "S": "shield", "INS": "instrument",
         "A": "ammunition", "LA": "armour", "MA": "armour", "HA": "armour", "SCF": None, "OTH": None}
# Used up when used: goods to have several of, rather than things with a history.
USED_UP = {"potion", "scroll", "ammunition"}


def safe(name: str) -> str:
    """A name as a note can have it."""
    name = re.sub(r"\s*\(\*\)", "", name).replace("’", "'").replace(": ", ", ").replace("/", " or ")
    return re.sub(r"\s+", " ", re.sub(r'[\\:*?"<>|#^\[\]]', "", name)).strip(" .")


def load(folder: str, name: str) -> dict:
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return json.load(f)


class Books:
    """A copy of 5etools' data, with every magic item in one shape."""

    def __init__(self, folder: str):
        self.names = {b["source"]: b["name"] for b in load(folder, "books.json")["book"]}
        self.names.update({a["source"]: a["name"] for a in load(folder, "adventures.json")["adventure"]})
        base = load(folder, "items-base.json")
        self.shared = {(e["name"].lower(), e["source"].lower()): e for e in base["itemEntry"]}
        items = load(folder, "items.json")["item"]
        self.by_name = {(i["name"].lower(), i["source"].lower()): i for i in items + base["baseitem"]}
        self.items = [self.whole(i) for i in items]
        for v in load(folder, "magicvariants.json")["magicvariant"]:
            v = self.variant(v)
            if v:
                self.items.append(v)
        self.items = [i for i in self.items if i.get("rarity") in RARITIES and i["source"] not in SKIP_BOOKS]

    def whole(self, item: dict) -> dict:
        """An item written as a copy of another, with what it takes from that."""
        c = item.get("_copy")
        if not c:
            return item
        other = self.by_name.get((c["name"].lower(), c["source"].lower()))
        if not other:
            return item
        out = {k: v for k, v in self.whole(other).items() if k not in ("reprintedAs", "page")}
        out.update({k: v for k, v in item.items() if k != "_copy"})
        return out

    @staticmethod
    def variant(v: dict) -> dict | None:
        """`Flame Tongue`: one entry for any sword, which 5etools keeps apart from the rest."""
        own = v.get("inherits")
        if not own:
            return None
        out = {**own, "name": v["name"], "variant": True}
        out.setdefault("entries", v.get("entries", []))
        if v.get("reprintedAs"):
            out["reprintedAs"] = v["reprintedAs"]
        needs = [k for r in v.get("requires", []) for k in r]
        types = {str(r.get("type", "")).split("|")[0] for r in v.get("requires", [])}
        if "sword" in needs:
            out["kind"] = "sword"
        elif types & {"S"}:
            out["kind"] = "shield"
        elif types & {"LA", "MA", "HA"} or "armor" in needs:
            out["kind"] = "armour"
        elif types & {"A", "AF"} or "arrow" in needs:
            out["kind"] = "ammunition"
        else:
            out["kind"] = next((k for k in needs if k in ("axe", "bow", "crossbow", "hammer", "mace", "spear", "staff",
                                                         "dagger", "polearm")), "weapon")
        return out

    def book(self, item: dict) -> str:
        name = self.names.get(item["source"], item["source"])
        return f"{name}, page {item['page']}" if item.get("page") else name


def kind_of(item: dict) -> str:
    if item.get("kind"):
        return item["kind"]
    if item.get("staff"):
        return "staff"
    if item.get("tattoo"):
        return "tattoo"
    if item.get("baseItem"):
        return item["baseItem"].split("|")[0].lower()
    word = KINDS.get(str(item.get("type", "")).split("|")[0])
    if word:
        return word
    # The rest say it in their names: Bag of Holding, Quaal's Feather Token, Ioun Stone, Absorption.
    name = re.sub(r"\(.*?\)", "", item["name"]).split(",")[0].split(":")[0]
    head = re.split(r" (?:of|for|from|to|with) ", name.strip())[0].split()
    word = head[-1].lower() if head else ""
    return word if re.fullmatch(r"[a-z][a-z'-]{2,}", word) else "wondrous item"


class Text:
    """5etools' entries as Markdown."""

    def __init__(self, books: Books | None, item: dict):
        self.books, self.item = books, item

    def line(self, s: str) -> str:
        def field(m):
            v = self.item
            for part in m.group(1).split("."):
                v = v.get(part, "") if isinstance(v, dict) else ""
            return ", ".join(map(str, v)) if isinstance(v, list) else str(v)

        s = re.sub(r"\{\{(?:\w+ )?(?:item\.)?([\w.]+)\}\}", field, s)
        s = re.sub(r"\{=([\w.]+)(?:/\w+)?\}", field, s)
        was = None
        while was != s:  # tags may hold tags: the innermost first
            was = s
            s = re.sub(r"\{@(\w+)(?: ([^{}]*))?\}", self.tag, s)
        return s

    @staticmethod
    def tag(m) -> str:
        what, rest = m.group(1), m.group(2) or ""
        parts = rest.split("|")
        if what in ("b", "bold"):
            return f"**{rest}**"
        if what in ("i", "italic"):
            return f"*{rest}*"
        if what == "dc":
            return f"DC {parts[0]}"
        if what == "hit":
            return parts[0] if parts[0].startswith(("+", "-")) else f"+{parts[0]}"
        if what == "chance":
            return parts[1] if len(parts) > 1 and parts[1] else f"{parts[0]} percent"
        if what == "recharge":
            return f"(Recharge {parts[0] or 6})"
        if what == "h":
            return "*Hit:* "
        if what in ("dice", "damage", "d20", "scaledice", "scaledamage"):
            return (parts[1] if len(parts) > 1 and parts[1] else parts[0]).replace(";", " or ")
        if what in ("filter", "link", "note", "color", "book", "adventure", "quickref", "footnote", "area", "5etools"):
            return parts[0]
        # The rest are {@what name|book|text shown}.
        return parts[2] if len(parts) > 2 and parts[2] else parts[0]

    def cell(self, c) -> str:
        if isinstance(c, dict) and c.get("type") == "cell":
            r = c.get("roll", {})
            if "entry" in c:
                return self.cell(c["entry"])
            return str(r["exact"]) if "exact" in r else f"{r.get('min')}-{r.get('max')}"
        return " ".join(self.blocks(c, 4)).replace("\n", " ").replace("|", "\\|")

    def blocks(self, e, level: int = 3) -> list[str]:
        """Each a paragraph, list or table."""
        if isinstance(e, (str, int, float)):
            s = str(e)
            shared = re.fullmatch(r"\{#itemEntry ([^|}]+)(?:\|([^}]+))?\}", s.strip())
            if shared:
                key = (shared.group(1).lower(), (shared.group(2) or "DMG").lower())
                found = self.books.shared.get(key)
                return self.blocks(found.get("entriesTemplate") or found.get("entries", []), level) if found else []
            return [self.line(s)]
        if isinstance(e, list):
            return [b for x in e for b in self.blocks(x, level)]
        kind = e.get("type")
        if kind == "table":
            rows = [r["row"] if isinstance(r, dict) else r for r in e.get("rows", [])]
            if not rows:
                return []
            wide = max(len(r) for r in rows)
            heads = [self.cell(h) for h in e.get("colLabels", [])]
            table = [heads + [""] * (wide - len(heads)), ["---"] * wide]
            table += [[self.cell(c) for c in r] + [""] * (wide - len(r)) for r in rows]
            cap = [f"**{self.line(e['caption'])}**"] if e.get("caption") else []
            notes = self.blocks(e.get("footnotes", []), level)
            return cap + ["\n".join("| " + " | ".join(r) + " |" for r in table)] + notes
        if kind == "list":
            out = []
            for x in e.get("items", []):
                body = self.blocks(x, level + 1)
                out.append("- " + "\n\n".join(body).replace("\n", "\n  "))
            return ["\n".join(out)]
        body = self.blocks(e.get("entries", e.get("entry", [])), level + 1)
        name = self.line(e.get("name", ""))
        if name and body and kind != "section":
            end = "" if name[-1] in ".!?:" else "."
            body[0] = f"***{name}{end}*** {body[0]}" if not body[0].startswith(("|", "- ")) else f"***{name}{end}***\n\n{body[0]}"
        if kind in ("inset", "quote", "insetReadaloud"):
            return ["\n>\n".join("> " + b.replace("\n", "\n> ") for b in body)]
        return body


def attunement(item: dict) -> str:
    a = item.get("reqAttune")
    a = Text(None, item).line(a) if isinstance(a, str) else a
    return "" if not a else "needed" if a is True else "needed" if a == "optional" else f"needed, {a}"


def quoted(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def note_name(item: dict) -> str:
    return f"{safe(item['name'])} (rules)"


def write_notes(books: Books, items: list[dict]) -> int:
    os.makedirs(NOTES, exist_ok=True)
    for f in os.listdir(NOTES):
        path = os.path.join(NOTES, f)
        if f.endswith(".md"):
            with open(path, encoding="utf-8") as h:
                ours = MARK in h.read(600)
            if ours:
                os.remove(path)
    written = 0
    for i in items:
        path = os.path.join(NOTES, note_name(i) + ".md")
        if os.path.exists(path):
            print(f"kept your own {note_name(i)}")
            continue
        head = ["---", "components: [book-item]", f"kind: {quoted(kind_of(i))}", f"rarity: {i['rarity']}",
                f"attunement: {quoted(attunement(i))}", f"book: {quoted(books.book(i))}", "publish: false", MARK, "---"]
        body = Text(books, i).blocks(i.get("entries", [])) or ["The book has no text for it."]
        with open(path, "w", encoding="utf-8", newline="\n") as h:
            h.write("\n".join(head) + "\n" + "\n\n".join(body) + "\n")
        written += 1
    return written


def write_list(name: str, about: str, text: str) -> None:
    with open(os.path.join(LISTS, name + ".toml"), "w", encoding="utf-8", newline="\n") as h:
        h.write(f"# {about}\n# Written by scripts/magic_items.py: names and pages only. Don't edit it.\n{text}")


def values(names: list[str]) -> str:
    return "values = [\n" + "".join(f"  {quoted(n)},\n" for n in names) + "]\n"


def groups(of: dict[str, list[str]]) -> str:
    return "[groups]\n" + "".join(f"{quoted(k)} = [{', '.join(map(quoted, sorted(v)))}]\n" for k, v in sorted(of.items()))


def write_lists(books: Books, items: list[dict]) -> None:
    kinds, pages, attuned = {}, {}, {}
    for i in items:
        name = safe(i["name"])
        kinds.setdefault(kind_of(i), []).append(name)
        pages.setdefault(books.book(i), []).append(name)
        if attunement(i):
            attuned.setdefault(attunement(i), []).append(name)
    for r in RARITIES:
        of = sorted((i for i in items if i["rarity"] == r), key=lambda i: i["name"].lower())
        end = r.replace(" ", "-")
        lasting = [safe(i["name"]) for i in of if kind_of(i) not in USED_UP]
        write_list(f"magic-items-{end}", f"Magic items from the books: {r}.", values(lasting))
        used = [safe(i["name"]) for i in of if kind_of(i) in USED_UP]
        if used:
            write_list(f"magic-goods-{end}", f"Potions, scrolls and the like from the books: {r}.", values(used))
    write_list("magic-item-kinds", "What each magic item from the books is.", groups(kinds))
    write_list("magic-item-books", "Where each magic item is printed.", groups(pages))
    write_list("magic-item-attunement", "The magic items from the books that need attunement.", groups(attuned))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="folder", required=True, help="a 5etools folder, or its data folder")
    ap.add_argument("--lists", action="store_true", help="write the generators' lists as well")
    ap.add_argument("--no-notes", action="store_true", help="leave the rules notes alone")
    a = ap.parse_args()
    folder = next((f for f in (os.path.join(a.folder, "data"), a.folder)
                   if os.path.isfile(os.path.join(f, "items.json"))), None)
    if not folder:
        print(f"No items.json in {a.folder}: give the folder 5etools is in.", file=sys.stderr)
        return 1
    books = Books(folder)
    # The newest printing of each. Two different items of one name: the first keeps it.
    items, seen = [], set()
    for i in sorted(books.items, key=lambda i: (bool(i.get("variant")), i["name"])):
        name = safe(i["name"]).lower()
        if i.get("reprintedAs") or name in seen:
            continue
        seen.add(name)
        items.append(i)
    if a.lists:
        write_lists(books, items)
    if not a.no_notes:
        print(f"{write_notes(books, items)} rules notes in docs/Rulebooks/Items, on this PC only")
    print(f"{len(items)} magic items")
    return 0


if __name__ == "__main__":
    sys.exit(main())
