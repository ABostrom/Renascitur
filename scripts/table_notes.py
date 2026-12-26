"""Write the generators' lists as table notes, to roll on or choose from by hand.

    python scripts/table_notes.py           # write docs/Story/Tables/
    python scripts/table_notes.py --check   # say which notes are out of date, write nothing

The lists in `.lorewright/lists/` are the source: edit those, never the notes. Story notes stay off
the public site, so the tables do too.
"""
from __future__ import annotations
import datetime, glob, os, re, sys

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 and older
    tomllib = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = os.path.join(ROOT, ".lorewright", "lists")
OUT = os.path.join(ROOT, "docs", "Story", "Tables")

PEOPLES = ["imperial", "thraysian", "dwarven", "rahalan", "mokoweri", "arcturian", "velkhar"]
# How a list's ending reads, where the ending alone isn't clear.
ENDINGS = {"arcturian": "the human north", "imperial": "the Empire", "thraysian": "Qethusiyya", "dwarven": "the holds",
           "rahalan": "the Rahalan", "velkhar": "Khalgar", "mokoweri": "Mokoweri",
           "flamebound": "the Flamebound", "icebound": "the Icebound", "stormbound": "the Stormbound", "tidebound": "the Tidebound"}

# note -> (what it's for, [(heading, list name)]). A list's own variants (`fears-dwarven`) follow it.
NOTES = {
    "Tables for People": ("Someone the players have just decided to talk to.", [
        ("What they do", "trades"), ("What they are like", "qualities"), ("How they come across", "manners"),
        ("What they want", "wants"), ("What they fear", "fears"), ("What happened to them", "past"),
        ("What they have on them", "carries")]),
    "Tables for Towns": ("What a place keeps, fears and gets wrong.", [
        ("What it is known for", "town-known-for"), ("What is going wrong", "troubles"), ("What it keeps up", "customs"),
        ("What it will not do", "taboos"), ("How magic touches it", "magic"), ("How it holds the dark off", "defenses"),
        ("What stands there", "buildings"), ("What an inn is known for", "rooms"), ("What it lives on", "work")]),
    "Tables for Factions": ("A guild, gang or council, and the family across the street.", [
        ("What sort", "local-factions"), ("What it has its hand on", "faction-holds"), ("How it gets its way", "faction-methods"),
        ("What it is after", "faction-wants"), ("What is wrong inside it", "faction-troubles"),
        ("What people say", "faction-known-for"), ("What people say of a family", "family-known-for"),
        ("What a family is after", "family-wants"), ("What a family is hiding", "family-troubles"),
        ("Posts in the world's own factions", "posts")]),
    "Tables for Faiths": ("A temple, a sect, or a cellar with the door shut.", [
        ("How the faithful gather", "faiths"), ("What they hold to be true", "beliefs"), ("What they do together", "rites"),
        ("What they forbid", "forbids"), ("The heresy", "heresies"), ("What they are after", "faith-wants"),
        ("What is wrong inside it", "faith-troubles")]),
    "Tables for Customs and Tales": ("Feasts, rumours and bad signs.", [
        ("What sort of custom", "traditions"), ("When it is kept", "tradition-when"), ("What is done", "tradition-acts"),
        ("What people say it is for", "tradition-meaning"), ("What is going wrong with it", "tradition-troubles"),
        ("What the story is about", "legend-subjects"), ("How somebody tells it", "legend-tellings"),
        ("How they came to hear of it", "rumour-sources"), ("What there is to find", "legend-truths"), ("What was seen", "omen-signs"), ("What people take it to mean", "omen-readings")]),
    "Tables for Villains and Jobs": ("Something to do, and someone to blame.", [
        ("Who the villain is", "villains"), ("What they are trying to do", "villain-schemes"), ("How they work", "villain-methods"),
        ("Where they can be got at", "villain-weaknesses"), ("The job", "jobs"), ("What is happening", "job-situations"),
        ("What the players are not told", "job-twists"), ("The choice at the end", "job-choices"), ("If they walk away", "job-stakes")]),
    "Tables for the Road": ("Between one light and the next.", [
        ("Who is on the road", "road"), ("Why", "errands"), ("What sort of band", "companies"), ("What a band is after", "company-wants"),
        ("What is wrong inside a band", "company-troubles"), ("What is beside the road", "waysides"), ("What the ruin was", "ruins"),
        ("What ended it", "ruin-past"), ("What is there now", "ruin-now"), ("What people say of the place", "known-for")]),
    "Tables for Shops": ("A door with a bell on it. Prices are for a fair shop: take a fifth off a cheap one, add a third at a dear one.", [
        ("What sort of shop", "shops"), ("How it bargains", "haggling"), ("What it can't get", "shortages"), ("What people say of it", "shop-known-for"),
        ("On the shelves", "stock"), ("What the place lives on, and sells too much of", "goods"), ("What it does besides sell", "services"),
        ("The piece worth asking about", "wares"), ("What sets the piece apart", "ware-marks"), ("What the shop says of the piece", "ware-said"),
        ("How the piece is tied to local lore", "ware-lore"), ("What the keeper is hiding", "shop-secrets"), ("What there is to notice", "secret-signs"),
        ("What is true", "secret-truths"), ("The choice at the end", "secret-choices"), ("If they leave it alone", "secret-stakes")]),
    "Tables for Things": ("What is in the pocket, the chest or the grave.", [
        ("Weapons", "weapons"), ("What it is made of", "metal"), ("What sets it apart", "weapon-marks"), ("What it has been through", "weapon-past"),
        ("What is said of a fine one", "weapon-quirks"), ("Keepsakes", "keepsakes"), ("What sets a keepsake apart", "keepsake-marks"),
        ("Where a keepsake has been", "keepsake-past"), ("What state it is in", "conditions"),
        ("What a powerful magic item does to a room", "magic-signs"), ("What a magic item has been through", "magic-bearers"),
        ("What is wrong with a magic item", "magic-curses"), ("Where an old one was seen, or lost", "magic-events"),
        ("Potions, scrolls and ammunition", "magic-goods")]),
    "Tables for Hoards": ("What is in the vault, the sarcophagus or the hole under the floor. The `hoard` generator puts them together.", [
        ("What a holder keeps it in", "hoard-kept"), ("What is hidden is in", "hoard-hidden"), ("What it is in, in a ruin", "hoard-ruin"),
        ("How it came to be there", "hoard-past"), ("Whose coins they are", "hoard-seals"),
        ("Stones, by what each is worth", "gems"), ("Works of art, by what each is worth", "art"),
        ("A people's lesser works, 25 or 250 gp", "art-low"), ("A people's great works, 750 gp and up", "art-high"),
        ("What ties a work of art to the lore", "art-tie")]),
    "Tables for History": ("What happened here, and who hasn't forgotten. The `history` and `ruin` generators put them together.", [
        ("What happened", "event-kinds"), ("What it was over", "event-over"), ("How it ended", "event-outcomes"), ("What it cost", "event-costs"),
        ("How it is remembered", "event-remembered"), ("What somebody whose people were there says", "tellings"),
        ("How a place fell for a while", "event-outcomes-fall"), ("Why it was won back or built again", "event-over-recovery"), ("What came of that", "event-outcomes-recovery"),
        ("What was lost", "lost-things"), ("What people say of what was lost", "lost-things-said"),
        ("Who built a ruin", "builders")]),
    "Tables for Encounters": ("What is out there, and what it is doing. The `encounter` generator puts them together for a party's level.", [
        ("What they are doing", "encounter-doing"), ("What makes it worse", "encounter-twists"), ("The ground", "encounter-ground"),
        ("A way out other than killing them all", "encounter-ways-out"), ("What a monster was once", "monster-once"),
        ("What it wants", "monster-wants"), ("Signs that it is near", "monster-signs"), ("How it goes about things", "monster-habits"),
        ("What undoes it", "monster-weaknesses"), ("What people say of it", "monster-known-for")]),
}


def lists() -> dict[str, tuple[list[str], dict[str, float]]]:
    """Every list by name: its values and their weights (1 where none is given)."""
    found = {}
    for path in glob.glob(os.path.join(LISTS, "*.toml")):
        with open(path, "rb") as f:
            data = tomllib.load(f)
        # The books' magic items and creatures by the hundred are for generators, not for a die.
        if data.get("values") and not os.path.basename(path).startswith(("magic-item-", "magic-items-", "creature")):
            found[os.path.basename(path)[:-5]] = (data["values"], data.get("weights", {}))
    return found


def worth(end: str) -> int:
    """`1000-icebound` -> 1000, so lists named for a price come cheapest first. 0 for the rest."""
    first = end.split("-")[0]
    return int(first) if first.isdigit() else 0


def variants(base: str, names, headed: set[str]) -> list[str]:
    """`fears` -> fears-imperial, fears-dwarven...: peoples first, in order, leaving out lists with a heading of their own."""
    ends = [n for n in names if n.startswith(base + "-") and n not in headed
            and not any(n.startswith(h + "-") and h.startswith(base + "-") for h in headed)]
    end = lambda n: n[len(base) + 1:]
    return sorted(ends, key=lambda n: (PEOPLES.index(end(n)) if end(n) in PEOPLES else len(PEOPLES), worth(end(n)), end(n)))


def table(values: list[str], weights: dict[str, float]) -> list[str]:
    """Rows numbered for one die. Weighted entries take more of its numbers."""
    shares = [weights.get(v, 1) for v in values]
    if len(set(shares)) > 1:
        size = [max(1, round(s / min(shares))) for s in shares]
        if sum(size) > 100:
            size = [max(1, round(s * 100 / sum(shares))) for s in shares]
    else:
        size = [1] * len(values)
    rows, at = [f"| d{sum(size)} | |", "|---|---|"], 1
    for value, n in zip(values, size):
        said = re.sub(r"\{([\d-]+)\*?\}", r"\1", value)  # a number left to the dice shows as its range
        said = re.sub(r"\{_lore\}", "a place or a name nearby", said)
        said = re.sub(r"\{\w[^}]*\}", "the next town", said).replace("|", "\\|")
        said = re.sub(r"^([a-z]+)-(shop|store|post)$", r"\1 \2", said)
        rows.append(f"| {at if n == 1 else f'{at}-{at + n - 1}'} | {said[:1].upper() + said[1:]} |")
        at += n
    if len(values) == 1:
        return [f"Only one: {said}."]  # nothing to roll
    return rows


def body(title: str, about: str, tables, found) -> str:
    headed = {name for _, ts in NOTES.values() for _, name in ts}
    out = [f"# {title}", "", about, "", "Roll the die named at the top of a table, or read down it and take what fits. "
           "Where a people has a table of its own, use either that or the general one.", ""]
    for heading, base in tables:
        out += [f"## {heading}", ""]
        for name in ([base] if base in found else []) + variants(base, found, headed):
            if name != base:
                end = name[len(base) + 1:]
                said = ENDINGS.get(end, end.replace("-", " "))
                if worth(end):
                    price, _, whose = end.partition("-")
                    said = f"{price} gp" + (f", {whose.title()}" if whose else "")
                if base == "beliefs" and end not in ENDINGS:
                    said = end.title()  # a god, or a hold
                out += [f"### {heading}: {said}", ""]
            out += table(*found[name]) + [""]
    return "\n".join(out).rstrip() + "\n"


def main() -> int:
    if tomllib is None:
        print("table notes: needs Python 3.11 or newer, skipped")
        return 0
    check, today, found, changed = "--check" in sys.argv, datetime.date.today().isoformat(), lists(), 0
    for title, (about, tables) in NOTES.items():
        path, text, created = os.path.join(OUT, title + ".md"), body(title, about, tables, found), today
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
            if old.split("---\n", 2)[-1] == text:
                continue
            was = re.search(r"^created: '?([\d-]+)", old, re.M)
            created = was[1] if was else today
        changed += 1
        print(("out of date: " if check else "wrote ") + title)
        if not check:
            os.makedirs(OUT, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(f"---\ncomponents: [essay]\nstatus: draft\ntags:\n  - tables\naliases: []\n"
                        f"created: '{created}'\nupdated: '{today}'\n---\n{text}")
    return 1 if check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
