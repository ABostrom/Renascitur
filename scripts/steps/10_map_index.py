"""Write maps/notes.js, the list of notes the map editor offers."""
NAME = "Map editor note list"
STAGE = "views"
ORDER = 10


def run(ctx):
    return ctx.script("map_index.py").returncode == 0
