"""Cook with Lorewright: place maps, the World Map page and the map report, in one go."""
import os
import shutil

NAME = "Cook (lorewright build)"
STAGE = "views"
ORDER = 15


def find_lorewright():
    """The Lorewright command line: $LOREWRIGHT, then PATH, then where the Windows app installs it."""
    found = os.environ.get("LOREWRIGHT")
    if found and os.path.isfile(found):
        return found
    for name in ("lorewright-cli", "lorewright"):
        found = shutil.which(name)
        if found:
            return found
    local = os.environ.get("LOCALAPPDATA")
    if local:
        exe = os.path.join(local, "Lorewright", "current", "lorewright-cli.exe")
        if os.path.isfile(exe):
            return exe
    return None


def run(ctx):
    cli = find_lorewright()
    if not cli:
        ctx.notes.append("Lorewright not found: the Python map steps ran instead (set LOREWRIGHT to its CLI).")
        return True
    done = ctx.run(cli, "--root", ctx.root, "build", "--steps", "place-maps,world-map,map-report")
    if done.returncode != 0:
        ctx.notes.append("lorewright build failed: the Python map steps ran instead.")
        return True
    # The Python steps that do the same job skip themselves.
    ctx.cooked = True
    return True
