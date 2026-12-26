"""Creatures from Aaron's books, out of a copy of 5etools' data.

    python scripts/creatures.py --from "C:/5etools"           # the stat blocks, as notes on this PC only
    python scripts/creatures.py --from "C:/5etools" --lists   # the generators' lists as well

It works as `magic_items.py` does. Two things come out of it:

- Every creature's stat block, one note each, in `docs/Rulebooks/Creatures/`. Git ignores that folder and the
  notes say `publish: false`, so the text stays on this PC. `Ghoul` in an encounter is the note `Ghoul (stats)`.
- With `--lists`: names, challenge ratings, kinds, sorts of ground, books and pages only, in `.lorewright/lists/`,
  for the generators. Those are in the repo.

People with a name of their own (an adventure's villain) are left out: this world has its own. One printed again
in a newer book is listed once, from the newer one. Stdlib only.
"""
from __future__ import annotations
import argparse, copy, glob, json, os, re, sys

from magic_items import LISTS, ROOT, Text, groups, load, quoted, safe, values

NOTES = os.path.join(ROOT, "docs", "Rulebooks", "Creatures")
MARK = "made_by: scripts/creatures.py"
# Books that are a joke or another game's world, by 5etools' short name: no creature of theirs is listed.
SKIP_BOOKS = {"WoW", "ICC", "WttHC", "HftT", "MCV3MC", "MFF", "RMBRE", "AWM", "MGELFT", "AI", "HAT-TG", "RMR", "SADS"}
SKIP_STARTS = ("NRH-",)

XP = {"0": 10, "1/8": 25, "1/4": 50, "1/2": 100, "1": 200, "2": 450, "3": 700, "4": 1100, "5": 1800, "6": 2300,
      "7": 2900, "8": 3900, "9": 5000, "10": 5900, "11": 7200, "12": 8400, "13": 10000, "14": 11500, "15": 13000,
      "16": 15000, "17": 18000, "18": 20000, "19": 22000, "20": 25000, "21": 33000, "22": 41000, "23": 50000,
      "24": 62000, "25": 75000, "26": 90000, "27": 105000, "28": 120000, "29": 135000, "30": 155000}
SIZES = {"T": "tiny", "S": "small", "M": "medium", "L": "large", "H": "huge", "G": "gargantuan"}
GROUNDS = ["arctic", "coastal", "desert", "forest", "grassland", "hill", "mountain", "swamp", "underdark",
           "underwater", "urban"]
KINDS = ["aberration", "beast", "celestial", "construct", "dragon", "elemental", "fey", "fiend", "giant", "humanoid",
         "monstrosity", "ooze", "plant", "undead"]

# The people a fight in this world is with. The books' other peoples (elves, gith, kobolds) don't live here, so
# only stat blocks that could be anybody are named.
PEOPLE = {
    "outlaws": ["Bandit", "Bandit Captain", "Bandit Crime Lord", "Bandit Deceiver", "Tough", "Tough Boss", "Scout",
                "Scout Captain", "Spy", "Spy Master", "Assassin", "Berserker", "Berserker Commander", "Master Thief",
                "Archer", "Swashbuckler", "Goon"],
    "pirates": ["Pirate", "Pirate Captain", "Pirate Admiral", "Pirate Bosun", "Pirate First Mate", "Tough", "Scout"],
    "soldiers": ["Guard", "Guard Captain", "Knight", "Questing Knight", "Warrior Infantry", "Warrior Veteran",
                 "Warrior Commander", "Archer", "Scout", "Scout Captain", "Champion", "Warlord", "Gladiator", "Soldier"],
    "cultists": ["Cultist", "Cultist Fanatic", "Cultist Hierophant", "Aberrant Cultist", "Warlock of the Great Old One",
                 "Necromancer Wizard", "Death Cultist", "Spy", "Assassin", "Berserker"],
    "mages": ["Mage", "Mage Apprentice", "Archmage", "Apprentice Wizard", "Abjurer Wizard", "Conjurer Wizard",
              "Diviner Wizard", "Enchanter Wizard", "Evoker Wizard", "Illusionist Wizard", "Necromancer Wizard",
              "Transmuter Wizard", "Guard", "Guard Captain", "Spy"],
}
# The books generators choose from by themselves: monsters for any world, not one setting's or one adventure's.
# The rest are in the lists all the same, to be chosen by hand.
ANY_WORLD = {"XMM", "MM", "MPMM", "MTF", "VGM", "FTD", "BGG", "VRGR", "RHW", "EGW", "ToA", "GoS", "CoS", "IDRotF"}
# Named for what this world hasn't got: other games' peoples, gods and planes, and the mind flayers (there is one
# Ilithid here, and it is Syuul).
NOT_HERE = re.compile(r"mind flayer|illithi|ulitharid|elder brain|alhoon|mindwitness|intellect devourer|neothelid|gnome"
                      r"|slaad|gith|gnoll|drow|duergar|derro|yuan-ti|kobold|kuo-toa|sahuagin|merfolk|aarakocra|lizardfolk"
                      r"|locathah|minotaur|centaur|firenewt|grung|vegepygmy|grimlock|orc\b|dwarf|elf\b|elven|modron|flumph"
                      r"|strahd|barovia|imix|yeenoghu|zuggtmoy|demogorgon|ashmouth|baphomet|kostchtchie|bane\b|bhaal|myrkul"
                      r"|lolth|orcus|kyuss|tiamat|vecna|asmodeus|osybus|chardalyn|thayan|netherese|reduced-threat|abishai"
                      r"|draconian|dragonflesh|kenku|xvart|thri-kreen|quaggoth|troglodyte|aeorian|allowak|swavain|chitine|choldrith"
                      r"|drider|tanarukk|draegloth|yochlol|mordenheim|bigby|tlincalli|merrow|nagpa|egg hunter|kruthik|kraken priest"
                      r"|totem|vampirate|\((?!stats)", re.I)
NOT_HERE_TAGS = {"gith", "goblinoid", "mind flayer", "yuan-ti", "lycanthrope", "elf", "gnoll", "dwarf", "warforged",
                 "lizardfolk", "titan", "nerubian", "angel", "inevitable", "cattle"}


def merge(old: dict, new: dict, mod: dict) -> dict:
    """A creature written as a copy of another: what it takes, then what it changes."""
    out = {k: copy.deepcopy(v) for k, v in old.items() if k not in ("reprintedAs", "isNpc", "isNamedCreature")}
    if "page" not in new:
        out.pop("page", None)
    out.update({k: v for k, v in new.items() if k != "_copy"})
    named = lambda x: x.get("name") if isinstance(x, dict) else x
    for prop, ops in mod.items():
        for op in ops if isinstance(ops, list) else [ops]:
            if op == "remove":
                out.pop(prop, None)
            if not isinstance(op, dict):
                continue
            mode, items = op.get("mode"), op.get("items", [])
            items = items if isinstance(items, list) else [items]
            if mode == "replaceTxt":
                swap = lambda s: re.sub(op["replace"], lambda _: op["with"], s, flags=re.I if "i" in op.get("flags", "") else 0)
                deep = lambda e: (swap(e) if isinstance(e, str) else [deep(x) for x in e] if isinstance(e, list)
                                  else {k: deep(v) for k, v in e.items()} if isinstance(e, dict) else e)
                for p in ("trait", "action", "bonus", "reaction", "legendary") if prop in ("*", "_") else (prop,):
                    if p in out:
                        out[p] = deep(out[p])
                continue
            have = out.get(prop)
            if not isinstance(have, list):
                have = []
            if mode in ("appendArr", "appendIfNotExistsArr"):
                out[prop] = have + [i for i in items if mode == "appendArr" or i not in have]
            elif mode == "prependArr":
                out[prop] = items + have
            elif mode == "insertArr":
                at = op.get("index", len(have))
                out[prop] = have[:at] + items + have[at:]
            elif mode in ("replaceArr", "replaceOrAppendArr"):
                gone = op.get("replace")
                at = next((n for n, x in enumerate(have) if named(x) == gone or isinstance(gone, dict) and n == gone.get("index")), None)
                out[prop] = have + items if at is None else have[:at] + items + have[at + 1:]
            elif mode == "removeArr":
                gone = op.get("names", op.get("items", []))
                gone = gone if isinstance(gone, list) else [gone]
                out[prop] = [x for x in have if named(x) not in gone]
    return out


class Bestiary:
    """Every creature in the copy, in one shape."""

    def __init__(self, folder: str):
        self.names = {b["source"]: b["name"] for b in load(folder, "books.json")["book"]}
        self.names.update({a["source"]: a["name"] for a in load(folder, "adventures.json")["adventure"]})
        self.by_name, raw = {}, []
        for path in sorted(glob.glob(os.path.join(folder, "bestiary", "bestiary-*.json"))):
            raw += load(*os.path.split(path))["monster"]
        self.by_name = {(m["name"].lower(), m["source"].lower()): m for m in raw}
        self.all = [self.whole(m) for m in raw]

    def whole(self, m: dict) -> dict:
        c = m.get("_copy")
        other = c and self.by_name.get((c["name"].lower(), c["source"].lower()))
        return merge(self.whole(other), m, c.get("_mod") or {}) if other else m

    def book(self, m: dict) -> str:
        name = self.names.get(m["source"], m["source"])
        return f"{name}, page {m['page']}" if m.get("page") else name

    def listed(self) -> list[dict]:
        """One of each, the newest printing, without named people and those with no challenge rating."""
        out, seen = [], set()
        # A plain printing before a copy of another, so `Ghoul` is the Monster Manual's.
        for m in sorted(self.all, key=lambda m: ("_copy" in self.by_name[(m["name"].lower(), m["source"].lower())], m["name"].lower())):
            name = safe(m["name"]).lower()
            if (m.get("reprintedAs") or m.get("isNpc") or m.get("isNamedCreature") or challenge(m) not in XP
                    or m["source"] in SKIP_BOOKS or m["source"].startswith(SKIP_STARTS) or name in seen):
                continue
            seen.add(name)
            out.append(m)
        return sorted(out, key=lambda m: m["name"].lower())


def challenge(m: dict) -> str:
    cr = m.get("cr")
    return str(cr.get("cr") if isinstance(cr, dict) else cr)


def kind_of(m: dict) -> str:
    t = m.get("type")
    t = t.get("type") if isinstance(t, dict) else t
    if isinstance(t, dict):
        t = t["choose"][0]
    return t if t in KINDS else "monstrosity"


def tags_of(m: dict) -> set[str]:
    t = m.get("type")
    tags = t.get("tags", []) if isinstance(t, dict) else []
    return {(x if isinstance(x, str) else x["tag"]).lower() for x in tags}


def grounds_of(m: dict) -> list[str]:
    found = m.get("environment") or []
    return GROUNDS if "any" in found else [g for g in GROUNDS if g in found]


def sorts_of(m: dict) -> set[str]:
    """The groups it is in for this world, beside its kind: who a generator may put somewhere of its own accord."""
    kind, tags, name = kind_of(m), tags_of(m), m["name"]
    out = {sort for sort, people in PEOPLE.items() if name in people}
    if m["source"] not in ANY_WORLD:
        return out
    if "slaad" in name.lower() and kind == "aberration":
        return out | {"slaads"}
    if "goblinoid" in tags and re.match(r"(?:hob)?goblin|bugbear", name, re.I):
        out.add("hobgoblins")
    if kind == "undead" and re.search(r"vampir|nosferatu", name, re.I) and not NOT_HERE.search(name):
        return out | {"vampires"}
    if "dinosaur" in tags:
        return out | {"dinosaurs"}
    if kind in ("humanoid", "fey", "celestial", "giant", "dragon") or tags & NOT_HERE_TAGS or NOT_HERE.search(name):
        return out
    return out | {{"aberration": "aberrations", "undead": "restless", "beast": "wild", "monstrosity": "wild", "plant": "growing",
                   "ooze": "oozes", "construct": "machines", "elemental": "elementals", "fiend": "fiends"}[kind]}


class Block(Text):
    """A stat block as Markdown."""

    @staticmethod
    def tag(m) -> str:
        what, rest = m.group(1), m.group(2) or ""
        words = {"atkr": {"m": "*Melee Attack Roll:*", "r": "*Ranged Attack Roll:*", "m,r": "*Melee or Ranged Attack Roll:*"},
                 "atk": {"mw": "*Melee Weapon Attack:*", "rw": "*Ranged Weapon Attack:*", "ms": "*Melee Spell Attack:*",
                         "rs": "*Ranged Spell Attack:*", "mw,rw": "*Melee or Ranged Weapon Attack:*"}}
        if what in words:
            return words[what].get(rest, "*Attack:*")
        saves = {"str": "Strength", "dex": "Dexterity", "con": "Constitution", "int": "Intelligence", "wis": "Wisdom",
                 "cha": "Charisma"}
        plain = {"actSaveFail": "*Failure:*", "actSaveSuccess": "*Success:*", "actSaveSuccessOrFail": "*Failure or Success:*",
                 "actTrigger": "*Trigger:*", "actResponse": "*Response:*", "hom": "*Hit or Miss:* ", "m": "*Miss:* "}
        if what == "actSave":
            return f"*{saves.get(rest, rest)} Saving Throw:*"
        return plain[what] if what in plain else Text.tag(m)

    def said(self, e) -> str:
        """`fire, cold (from nonmagical attacks)`: a list of damage types, conditions or languages."""
        out = []
        for x in e or []:
            if isinstance(x, dict):
                inner = next((x[k] for k in ("immune", "resist", "vulnerable", "conditionImmune") if k in x), None)
                x = " ".join(filter(None, [x.get("preNote"), self.said(inner) if inner else x.get("special"), x.get("note")]))
            out.append(self.line(str(x)))
        return ", ".join(out)

    def ac(self) -> str:
        out = []
        for a in self.item.get("ac", []):
            if isinstance(a, dict):
                whence = ", ".join(a.get("from", []))
                a = a.get("special") or f"{a['ac']}{f' ({whence})' if whence else ''} {a.get('condition', '')}".strip()
            out.append(self.line(str(a)))
        return ", ".join(out)

    def speed(self) -> str:
        sp, out = self.item.get("speed", {}), []
        if not isinstance(sp, dict):
            return f"{sp} ft."
        for k, v in sp.items():
            if k in ("canHover", "choose", "alternate"):
                continue
            n = f"{v['number']} ft. {v.get('condition', '')}".strip() if isinstance(v, dict) else f"{v} ft."
            out.append(n if k == "walk" else f"{k} {n}")
        return self.line(", ".join(out))

    def spells(self, s: dict) -> str:
        parts = [" ".join(self.line(h) for h in s.get("headerEntries", []))]
        def row(label, of):
            parts.append(f"**{label}:** " + ", ".join(self.line(x if isinstance(x, str) else x.get("entry", "")) for x in of))
        for key, label in (("constant", "Always"), ("will", "At will")):
            if s.get(key):
                row(label, s[key])
        for n, of in s.get("daily", {}).items():
            row(f"{n.rstrip('e')}/day{' each' if n.endswith('e') else ''}", of)
        for n, of in s.get("spells", {}).items():
            slots = f" ({of['slots']} slots)" if of.get("slots") else ""
            row("Cantrips" if n == "0" else f"Level {n}{slots}", of.get("spells", []))
        return f"***{self.line(s.get('name', 'Spellcasting'))}.*** " + "\n\n".join(p for p in parts if p)

    def text(self) -> str:
        m = self.item
        size = " or ".join(SIZES.get(s, s) for s in m.get("size", []))
        hp = m.get("hp", {})
        out = [f"*{size.capitalize()} {kind_of(m)}*".replace("* ", "*"), f"**Armour class** {self.ac()}",
               f"**Hit points** {hp.get('special') or hp.get('average', '')}" + (f" ({hp['formula']})" if hp.get("formula") else ""),
               f"**Speed** {self.speed()}"]
        stats = [m.get(k) for k in ("str", "dex", "con", "int", "wis", "cha")]
        if all(isinstance(s, int) for s in stats):
            out.append("| Str | Dex | Con | Int | Wis | Cha |\n|---|---|---|---|---|---|\n| "
                       + " | ".join(f"{s} ({(s - 10) // 2:+d})" for s in stats) + " |")
        pairs = lambda d: ", ".join(f"{k.title()} {v}" for k, v in (d or {}).items() if isinstance(v, str))
        rows = [("Saving throws", pairs(m.get("save"))), ("Skills", pairs(m.get("skill"))),
                ("Vulnerable to", self.said(m.get("vulnerable"))), ("Resists", self.said(m.get("resist"))),
                ("Immune to", ", ".join(filter(None, [self.said(m.get("immune")), self.said(m.get("conditionImmune"))]))),
                ("Senses", ", ".join(filter(None, [self.said(m.get("senses")), f"passive Perception {m.get('passive', '?')}"]))),
                ("Languages", self.said(m.get("languages"))),
                ("Challenge", f"{challenge(m)} ({XP[challenge(m)]:,} XP)")]
        out += [f"**{k}** {v}" for k, v in rows if v]
        spells = {}
        for s in m.get("spellcasting") or []:
            spells.setdefault(s.get("displayAs", "trait"), []).append(self.spells(s))
        for key, head in (("trait", "Traits"), ("action", "Actions"), ("bonus", "Bonus actions"), ("reaction", "Reactions"),
                          ("legendary", "Legendary actions"), ("mythic", "Mythic actions")):
            body = [b for e in m.get(key) or [] for b in self.blocks(e)] + spells.get(key, [])
            if body:
                out += [f"## {head}"] + body
        return "\n\n".join(out)


def write_notes(books: Bestiary, creatures: list[dict]) -> int:
    os.makedirs(NOTES, exist_ok=True)
    for f in os.listdir(NOTES):
        path = os.path.join(NOTES, f)
        if f.endswith(".md"):
            with open(path, encoding="utf-8") as h:
                ours = MARK in h.read(800)
            if ours:
                os.remove(path)
    written = 0
    for m in creatures:
        path = os.path.join(NOTES, f"{safe(m['name'])} (stats).md")
        if os.path.exists(path):
            print(f"kept your own {safe(m['name'])} (stats)")
            continue
        size = " or ".join(SIZES.get(s, s) for s in m.get("size", []))
        head = ["---", "components: [book-creature]", f"kind: {kind_of(m)}", f"challenge: {quoted(challenge(m))}",
                f"xp: {quoted(str(XP[challenge(m)]))}", f"size: {quoted(size)}", f"found_in: [{', '.join(grounds_of(m))}]",
                f"book: {quoted(books.book(m))}", "publish: false", MARK, "---"]
        with open(path, "w", encoding="utf-8", newline="\n") as h:
            h.write("\n".join(head) + "\n" + Block(None, m).text() + "\n")
        written += 1
    return written


def write_list(name: str, about: str, text: str) -> None:
    with open(os.path.join(LISTS, name + ".toml"), "w", encoding="utf-8", newline="\n") as h:
        h.write(f"# {about}\n# Written by scripts/creatures.py: names, numbers and pages only. Don't edit it.\n{text}")


def write_lists(books: Bestiary, creatures: list[dict]) -> None:
    of, crs, pages, kinds = {}, {}, {}, {}
    for m in creatures:
        name = safe(m["name"])
        for g in [f"CR {challenge(m)}", kind_of(m), *sorts_of(m), *grounds_of(m)]:
            of.setdefault(g, []).append(name)
        crs.setdefault(challenge(m), []).append(name)
        kinds.setdefault(kind_of(m), []).append(name)
        pages.setdefault(books.book(m), []).append(name)
    costs = "[costs]\n" + "".join(f"{quoted(f'CR {cr}')} = {xp}\n" for cr, xp in XP.items() if cr in crs)
    write_list("creatures", "Creatures from the books. A group is a challenge rating, a kind, a sort this world has"
               " (aberrations, restless, outlaws, wild...) or a ground.\n# `costs` is the XP each is worth in a fight.",
               values([safe(m["name"]) for m in creatures]) + costs + groups(of))
    write_list("creature-challenge", "The challenge rating of each creature from the books.", groups(crs))
    write_list("creature-kinds", "What each creature from the books is.", groups(kinds))
    write_list("creature-books", "Where each creature is printed.", groups(pages))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="folder", required=True, help="a 5etools folder, or its data folder")
    ap.add_argument("--lists", action="store_true", help="write the generators' lists as well")
    ap.add_argument("--no-notes", action="store_true", help="leave the stat blocks alone")
    a = ap.parse_args()
    folder = next((f for f in (os.path.join(a.folder, "data"), a.folder) if os.path.isdir(os.path.join(f, "bestiary"))), None)
    if not folder:
        print(f"No bestiary in {a.folder}: give the folder 5etools is in.", file=sys.stderr)
        return 1
    books = Bestiary(folder)
    creatures = books.listed()
    if a.lists:
        write_lists(books, creatures)
    if not a.no_notes:
        print(f"{write_notes(books, creatures)} stat blocks in docs/Rulebooks/Creatures, on this PC only")
    print(f"{len(creatures)} creatures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
