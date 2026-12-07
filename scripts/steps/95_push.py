"""Push master to origin, only when --push is given."""
NAME = "Push"
STAGE = "submit"
ORDER = 20


def run(ctx):
    if not ctx.push:
        print("  not pushing (add --push to push)")
        return True
    r = ctx.run("git", "push", "origin", "master")
    if r.returncode:
        print("  push failed: the commit is kept locally")
        return False
    return True
