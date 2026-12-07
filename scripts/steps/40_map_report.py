"""Show what's placed, which region each place sits in, and where the map and the notes disagree."""
NAME = "Map and notes report"
STAGE = "report"
ORDER = 40


def run(ctx):
    return ctx.script("map_sync.py").returncode == 0
