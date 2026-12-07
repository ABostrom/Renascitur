"""Commit everything that changed in the vault, with the message given to -m."""
NAME = "Commit"
STAGE = "submit"
ORDER = 10


def run(ctx):
    if not ctx.message:
        print("  no -m message, so nothing committed")
        return True
    if ctx.git("add", "-A").returncode:
        return False
    if not ctx.git("status", "--porcelain").stdout.strip():
        print("  nothing changed, nothing to commit")
        return True
    r = ctx.git("commit", "-q", "-m", ctx.message)
    if r.returncode:
        print(r.stderr.strip())
        return False
    print("  " + ctx.git("log", "-1", "--format=%h %s").stdout.strip())
    return True
