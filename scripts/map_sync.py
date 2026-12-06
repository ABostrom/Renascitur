"""Read the map data (maps/renascita.json) and connect it to the notes.

    python scripts/map_sync.py                 # report: what's placed, what sits where, what disagrees
    python scripts/map_sync.py --write         # fill empty province/continent fields from the map
    python scripts/map_sync.py --near "Lion's Rest"      # nearest places to one note
    python scripts/map_sync.py --render out.jpg          # the map with every feature labelled (needs Pillow)
    python scripts/map_sync.py --obsidian      # write docs/World Map.md for the Obsidian Leaflet plugin

Coordinates are fractions of the map image (x from the left, y from the top). Nothing here invents
lore: --write only fills a field that is empty, from where Aaron drew the place.
"""
from __future__ import annotations
import argparse, json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_vault import DOCS, ROOT, load, links  # noqa: E402

DATA = os.path.join(ROOT, "maps", "renascita.json")
IMAGE = os.path.join(ROOT, "images", "maps", "renascita-map.jpg")
ASPECT = 4500 / 6000  # height / width of the map image, so distances aren't squashed


def read_data():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)["features"]


def inside(pt, poly):
    x, y = pt
    hit = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def in_area(pt, f):
    return f["kind"] == "area" and any(inside(pt, part) for part in f["parts"])


def points_of(f):
    """Points that stand for a feature: the point itself, or its vertices and midpoints."""
    if f["kind"] == "point":
        return [f["at"]]
    pts = []
    for part in f["parts"]:
        for a, b in zip(part, part[1:]):
            pts += [a, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]]
        pts.append(part[-1])
    return pts


def centre(f):
    pts = points_of(f)
    return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]


def dist(a, b):
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * ASPECT)


def gap(f, g):
    return min(dist(a, b) for a in points_of(f) for b in points_of(g))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--near")
    ap.add_argument("--render")
    ap.add_argument("--obsidian", action="store_true")
    args = ap.parse_args()

    feats = read_data()
    notes = {n.stem: n for n in load()}

    def comps(name):
        return notes[name].components if name in notes else []

    def areas_of(name, comp):
        f = feats[name]
        out = []
        for other, g in feats.items():
            if other != name and comp in comps(other) and g["kind"] == "area":
                if any(in_area(p, g) for p in points_of(f)):
                    out.append(other)
        return out

    if args.near:
        f = feats.get(args.near)
        if not f:
            sys.exit(f"{args.near} isn't on the map yet.")
        ranked = sorted((gap(f, g), o) for o, g in feats.items() if o != args.near)
        print(f"Nearest to {args.near} (distance in map widths):")
        for d, o in ranked[:12]:
            print(f"  {d:.3f}  {o}  [{', '.join(comps(o)) or 'no note'}]")
        return

    if args.render:
        render(feats, comps, args.render)
        return
    if args.obsidian:
        obsidian(feats, comps)
        return

    places = [n for n in notes.values() if set(n.components) & {"settlement", "landmark", "region", "continent",
                                                                 "range", "waterway", "feature"}]
    placed = [n for n in places if n.stem in feats]
    print(f"{len(placed)} of {len(places)} places are on the map.")
    nonote = sorted(k for k in feats if k not in notes)
    if nonote:
        print("\nOn the map with no note yet (Claude makes these):")
        for k in nonote:
            print("  -", k)

    writes, problems = [], []
    for name in sorted(feats):
        n = notes.get(name)
        if not n:
            continue
        for field, comp in (("province", "region"), ("continent", "continent")):
            if field not in n.meta or comp in n.components:
                continue
            found = areas_of(name, comp)
            have = [os.path.basename(t) for t in links(n.meta.get(field, ""))]
            if not found:
                continue
            if have and have[0] not in found:
                problems.append(f"{name}: {field} says {have[0]}, the map puts it in {', '.join(found)}")
            elif not have and len(found) == 1:
                writes.append((n, field, found[0]))
            elif not have:
                problems.append(f"{name}: the map puts it in several {comp}s: {', '.join(found)}")
        if "waterway" in n.components:
            crossed = areas_of(name, "region")
            if crossed:
                print(f"  {name} runs through {', '.join(crossed)}")

    if writes:
        print(f"\n{'Filling' if args.write else 'Would fill'} from the map:")
        for n, field, value in writes:
            print(f"  {n.stem}: {field} = {value}")
            if args.write:
                fill(n.path, field, value)
    if problems:
        print("\nThe map and the notes disagree (ask Aaron which is right):")
        for p in problems:
            print("  -", p)


def fill(path, field, value):
    with open(path, encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    text = re.sub(rf"^{field}:[ \t]*(''|\"\")?[ \t]*$", f'{field}: "[[{value}]]"', text, count=1, flags=re.M)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


COLOURS = {"settlement": (138, 59, 18), "landmark": (91, 58, 138), "region": (47, 107, 47), "continent": (31, 78, 121),
           "range": (107, 91, 69), "waterway": (29, 111, 165), "feature": (63, 125, 63)}


def render(feats, comps, out):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(IMAGE).convert("RGB")
    w, h = im.size
    scale = 3000 / w
    im = im.resize((3000, round(h * scale)))
    w, h = im.size
    d = ImageDraw.Draw(im, "RGBA")
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    xy = lambda p: (p[0] * w, p[1] * h)
    for name, f in sorted(feats.items(), key=lambda kv: kv[1]["kind"] != "area"):
        col = next((COLOURS[c] for c in comps(name) if c in COLOURS), (170, 30, 30))
        if f["kind"] == "area":
            for part in f["parts"]:
                d.polygon([xy(p) for p in part], fill=col + (40,), outline=col + (255,))
        elif f["kind"] == "line":
            for part in f["parts"]:
                d.line([xy(p) for p in part], fill=col + (255,), width=5)
        else:
            x, y = xy(f["at"])
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col + (255,), outline=(255, 255, 255))
        x, y = xy(f["at"] if f["kind"] == "point" else centre(f))
        d.text((x + 9, y - 12), name, font=font, fill=(20, 15, 10), stroke_width=3, stroke_fill=(255, 250, 240))
    im.save(out, quality=85)
    print(f"Rendered {len(feats)} features to {out}")


def obsidian(feats, comps):
    """Leaflet plugin block: the image spans 0-100 on both axes; lat counts up from the bottom edge."""
    lines = ["---", "components: [index]", "status: draft", "tags: []", "aliases: [Map]", "---",
             "# World Map", "",
             "Written by `scripts/map_sync.py --obsidian` from `maps/renascita.json`. Edit the map in",
             "`maps/editor.html`, not here. Needs the Leaflet community plugin.", "",
             "```leaflet", "id: renascita-world", "image: [[renascita-map.jpg]]", "bounds: [[0, 0], [100, 133.33]]",
             "height: 800px", "lat: 50", "long: 66.67", "minZoom: -2", "maxZoom: 3", "defaultZoom: -1", "draw: false"]
    for name, f in sorted(feats.items()):
        x, y = f["at"] if f["kind"] == "point" else centre(f)
        lines.append(f"marker: default, {100 * (1 - y):.2f}, {133.33 * x:.2f}, [[{name}]]")
    lines += ["```", ""]
    out = os.path.join(DOCS, "World Map.md")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
    print(f"Wrote {out} with {len(feats)} markers")


if __name__ == "__main__":
    main()
