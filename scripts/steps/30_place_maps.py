"""Redraw the map at the top of every placed note, from maps/renascita.json."""
NAME = "Place page maps"
STAGE = "views"
ORDER = 30


def run(ctx):
    if getattr(ctx, "cooked", False):
        return True  # Lorewright's cook step did this.
    return ctx.script("map_sync.py", "--pages").returncode == 0
