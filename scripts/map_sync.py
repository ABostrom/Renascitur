"""Read the map data (maps/renascita.json) and connect it to the notes.

    python scripts/map_sync.py                 # report: what's placed, what sits where, what disagrees
    python scripts/map_sync.py --write         # fill empty province/continent fields from the map
    python scripts/map_sync.py --near "Lion's Rest"      # nearest places to one note
    python scripts/map_sync.py --render out.jpg          # the map with every feature labelled (needs Pillow)
    python scripts/map_sync.py --obsidian      # write docs/World Map.md for the Obsidian Leaflet plugin
    python scripts/map_sync.py --pages         # a map of each placed note, shown at the top of its page
    python scripts/map_sync.py --pages "Lion's Rest" "Al-Ramal"   # only these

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
    ap.add_argument("--pages", nargs="*", metavar="NOTE")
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
    if args.pages is not None:
        pages(feats, notes, comps, args.pages)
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


PAGE_DIR = os.path.join(ROOT, "images", "maps", "places")
PAGE_SIZE = (960, 640)
BLOCK = re.compile(r"\n%% map: start.*?%% map: end %%\n", re.S)
PLACE_COMPONENTS = {"settlement", "landmark", "region", "continent", "range", "waterway", "feature", "realm"}


def page_image(name):
    return f"{name} map.jpg"


def bbox(f):
    pts = points_of(f)
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def render_place(name, feats, comps, base, font_path):
    """A crop of the map around one place: it in red, its neighbours labelled, and a world inset."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = base.size
    ow, oh = PAGE_SIZE
    f = feats[name]
    x0, y0, x1, y1 = bbox(f)
    # Width of the view as a fraction of the map: wide enough for neighbours, never narrower than the place.
    sw = max(0.16, (x1 - x0) * 1.3, (y1 - y0) * 1.3 * (H / W) * (ow / oh))
    sw = min(sw, 1.0)
    sh = min(sw * (W * oh / ow) / H, 1.0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    L = min(max(cx - sw / 2, 0), 1 - sw)
    T = min(max(cy - sh / 2, 0), 1 - sh)
    im = base.crop((round(L * W), round(T * H), round((L + sw) * W), round((T + sh) * H))).resize((ow, oh), Image.LANCZOS)
    d = ImageDraw.Draw(im, "RGBA")
    xy = lambda p: ((p[0] - L) / sw * ow, (p[1] - T) / sh * oh)
    try:
        small, big = ImageFont.truetype(font_path, 15), ImageFont.truetype(font_path, 21)
    except OSError:
        small = big = ImageFont.load_default()
    red = (190, 25, 25)
    shown = []
    for other, g in feats.items():
        gx0, gy0, gx1, gy1 = bbox(g)
        if gx1 >= L and gx0 <= L + sw and gy1 >= T and gy0 <= T + sh:
            shown.append(other)
    # Areas under lines under points; the place itself on top.
    shown.sort(key=lambda o: (o == name, {"area": 0, "line": 1}.get(feats[o]["kind"], 2)))
    for other in shown:
        g, me = feats[other], other == name
        col = red if me else next((COLOURS[c] for c in comps(other) if c in COLOURS), (90, 90, 90))
        if g["kind"] == "area":
            for part in g["parts"]:
                d.polygon([xy(p) for p in part], fill=col + (55 if me else 22,), outline=col + (255,),
                          width=4 if me else 2)
        elif g["kind"] == "line":
            for part in g["parts"]:
                d.line([xy(p) for p in part], fill=col + (255 if me else 160,), width=6 if me else 3, joint="curve")
        else:
            x, y = xy(g["at"])
            r = 10 if me else 5
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,), outline=(255, 255, 255), width=3 if me else 2)
    # Labels: the place first, then neighbours where they don't collide.
    taken = []
    for other in sorted(shown, key=lambda o: (o != name, feats[o]["kind"] == "area")):
        g, me = feats[other], other == name
        x, y = xy(g["at"] if g["kind"] == "point" else centre(g))
        font = big if me else small
        box = d.textbbox((0, 0), other, font=font, stroke_width=3)
        tw, th = box[2] - box[0], box[3] - box[1]
        for dx, dy in ((12, -th / 2), (-12 - tw, -th / 2), (-tw / 2, 10), (-tw / 2, -10 - th)):
            r = (x + dx, y + dy, x + dx + tw, y + dy + th)
            if r[0] >= 2 and r[1] >= 2 and r[2] <= ow - 2 and r[3] <= oh - 2 and \
                    not any(r[0] < t[2] and t[0] < r[2] and r[1] < t[3] and t[1] < r[3] for t in taken):
                break
        else:
            if not me:
                continue
        taken.append(r)
        d.text((r[0], r[1]), other, font=font, fill=(115, 10, 10) if me else (25, 20, 15),
               stroke_width=3, stroke_fill=(255, 250, 240))
    if sw < 0.6:
        iw = 200
        ih = round(iw * H / W)
        inset = base.resize((iw, ih))
        ImageDraw.Draw(inset).rectangle([L * iw, T * ih, (L + sw) * iw, (T + sh) * ih], outline=red, width=3)
        # The corner that hides least of the place itself (bottom right when it's a tie).
        here = [xy(p) for p in points_of(f)]
        corners = [(ow - iw - 10, oh - ih - 10), (10, oh - ih - 10), (ow - iw - 10, 10), (10, 10)]
        cx0, cy0 = min(corners, key=lambda c: sum(c[0] - 6 <= x <= c[0] + iw + 6 and c[1] - 6 <= y <= c[1] + ih + 6
                                                   for x, y in here))
        im.paste((255, 250, 240), (cx0 - 4, cy0 - 4, cx0 + iw + 4, cy0 + ih + 4))
        im.paste(inset, (cx0, cy0))
    ImageDraw.Draw(im).rectangle([0, 0, ow - 1, oh - 1], outline=(60, 45, 30), width=3)
    return im


def set_block(path, name, placed):
    """Put (or take away) the generated map block just under the frontmatter. Touches nothing else."""
    with open(path, encoding="utf-8") as fh:
        raw = fh.read()
    text = raw.replace("\r\n", "\n")
    body_at = 0
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            nl = text.find("\n", end + 4)
            body_at = nl + 1 if nl != -1 else len(text)
    head, body = text[:body_at], text[body_at:]
    body = BLOCK.sub("", body, count=1) if BLOCK.match(body) else body
    if placed:
        if not body.startswith("\n"):
            body = "\n" + body  # a blank line between the map and the text
        body = ("\n%% map: start. Written by scripts/map_sync.py --pages from maps/renascita.json: "
                "edit the map, not this. %%\n"
                f"![[{page_image(name)}]]\n"
                "%% map: end %%\n") + body
    new = head + body
    if new != text:  # compared after line endings are evened out, so CRLF files aren't rewritten for nothing
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
        return True
    return False


def pages(feats, notes, comps, only):
    import io
    from PIL import Image
    base = Image.open(IMAGE).convert("RGB")
    base = base.resize((3000, round(base.size[1] * 3000 / base.size[0])), Image.LANCZOS)
    font = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSerif-Bold.ttf")
    if not os.path.exists(font):
        font = "DejaVuSerif-Bold.ttf"
    os.makedirs(PAGE_DIR, exist_ok=True)
    targets = only or sorted(n for n in notes if set(comps(n)) & PLACE_COMPONENTS)
    images = notes_changed = 0
    for name in targets:
        if name not in notes:
            print(f"  no note called {name}")
            continue
        placed = name in feats
        out = os.path.join(PAGE_DIR, page_image(name))
        if placed:
            buf = io.BytesIO()
            render_place(name, feats, comps, base, font).save(buf, "JPEG", quality=82, optimize=True)
            data = buf.getvalue()
            old = open(out, "rb").read() if os.path.exists(out) else None
            if data != old:
                with open(out, "wb") as fh:
                    fh.write(data)
                images += 1
        elif os.path.exists(out):
            os.remove(out)
            images += 1
        if set_block(notes[name].path, name, placed):
            notes_changed += 1
    if not only:  # images for notes that were renamed or deleted
        keep = {page_image(n) for n in notes if n in feats}
        for f in os.listdir(PAGE_DIR):
            if f.endswith(" map.jpg") and f not in keep:
                os.remove(os.path.join(PAGE_DIR, f))
                images += 1
    print(f"Updated {images} map images and {notes_changed} notes")


if __name__ == "__main__":
    main()
