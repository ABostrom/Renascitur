"""Write maps/notes.js: the vault's notes, for the map editor's list.

    python scripts/map_index.py

The editor is a local page (maps/editor.html), and browsers won't let a local page read a JSON file
beside it, so the list is written as a small script it loads instead. Run this after adding notes.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_vault import DOCS, ROOT, load  # noqa: E402

PLACE = {"continent", "region", "settlement", "landmark", "range", "waterway", "feature", "realm"}


def main():
    notes = []
    for n in load():
        if not n.components:
            continue
        notes.append({"name": n.stem, "components": n.components, "path": n.rel,
                      "place": bool(PLACE & set(n.components))})
    notes.sort(key=lambda n: (not n["place"], n["name"].lower()))
    out = os.path.join(ROOT, "maps", "notes.js")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Written by scripts/map_index.py. Don't edit by hand.\n")
        f.write("window.VAULT_NOTES = " + json.dumps(notes, ensure_ascii=False, indent=0) + ";\n")
    print(f"{len(notes)} notes ({sum(n['place'] for n in notes)} places) -> maps/notes.js")


if __name__ == "__main__":
    main()
