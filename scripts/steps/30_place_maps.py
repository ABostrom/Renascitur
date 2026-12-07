"""Redraw the map at the top of every placed note, from maps/renascita.json."""
NAME = "Place page maps"
STAGE = "views"
ORDER = 30


def run(ctx):
    return ctx.script("map_sync.py", "--pages").returncode == 0
