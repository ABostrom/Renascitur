"""Write the generators' lists as table notes, to roll on or choose from by hand."""
NAME = "Table notes"
STAGE = "build"
ORDER = 12


def run(ctx):
    return ctx.script("table_notes.py").returncode == 0
