"""Show what's placed, which region each place sits in, and where the map and the notes disagree."""
NAME = "Map and notes report"
STAGE = "report"
ORDER = 40


def run(ctx):
    if getattr(ctx, "cooked", False):
        return True  # Lorewright's cook step did this.
    return ctx.script("map_sync.py").returncode == 0
