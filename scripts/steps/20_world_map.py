"""Rewrite docs/World Map.md (an Obsidian Leaflet map with a pin per placed note)."""
NAME = "World Map page"
STAGE = "views"
ORDER = 20


def run(ctx):
    if getattr(ctx, "cooked", False):
        return True  # Lorewright's cook step did this.
    return ctx.script("map_sync.py", "--obsidian").returncode == 0
