"""One line saying what this step does: it shows in `submit.py --list`.

Copy this file to a name without the leading underscore, e.g. `35_region_lists.py`. The number only
sorts files in a folder listing; ORDER below decides the order within a stage.
"""
NAME = "Example step"
STAGE = "views"    # build, views, report, check or submit
ORDER = 50         # lower runs first within the stage
BLOCKING = True    # does a failure stop the submit? (report steps never block unless you say so)
ENABLED = True     # False switches the step off without deleting it


def run(ctx):
    """Do the work. Return False (or raise) if it failed; anything else counts as done.

    ctx.root          the vault folder (Renascitur-Lore)
    ctx.script(name, *args)   run a script in scripts/ with this Python
    ctx.run(*cmd)     run any command in the vault folder
    ctx.git(*args)    run git and capture its output
    ctx.message, ctx.push, ctx.commit   the submit options
    ctx.notes.append(line)    show a line after the summary
    """
    return ctx.script("map_sync.py", "--near", "Lion's Rest").returncode == 0
