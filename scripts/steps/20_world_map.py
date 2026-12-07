"""Rewrite docs/World Map.md (an Obsidian Leaflet map with a pin per placed note)."""
NAME = "World Map page"
STAGE = "views"
ORDER = 20


def run(ctx):
    return ctx.script("map_sync.py", "--obsidian").returncode == 0
