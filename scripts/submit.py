"""Run the vault tools in order, then commit (and optionally push) the result.

    python scripts/submit.py -m "feat(pyrosia): add Ashgatar"          # tools, check, commit
    python scripts/submit.py -m "..." --push                            # ...and push master to origin
    python scripts/submit.py --no-commit                                # tools and check only

Steps, in order (add new tools to STEPS):
  1. map_index.py           the map editor's note list (maps/notes.js)
  2. map_sync.py --obsidian docs/World Map.md
  3. map_sync.py --pages    the map at the top of every placed note
  4. map_sync.py            report where the map and the notes disagree (shown, never blocks)
  5. check_vault.py         errors stop the submit; warnings (unwritten notes) don't
  6. git commit             everything changed in the vault
  7. git push               only with --push
"""
from __future__ import annotations
import argparse, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

# (title, script and arguments, does a failure stop the submit?)
STEPS = [
    ("Map editor note list", ["map_index.py"], True),
    ("World Map page", ["map_sync.py", "--obsidian"], True),
    ("Place page maps", ["map_sync.py", "--pages"], True),
    ("Map and notes report", ["map_sync.py"], False),
]


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, text=True, encoding="utf-8", errors="replace", **kw)


def git(*args, check=True):
    r = run(["git", *args], capture_output=True)
    if check and r.returncode:
        sys.exit(f"git {' '.join(args)} failed:\n{r.stderr.strip()}")
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-m", "--message", help="commit message, e.g. feat(geography): place the Ashen Range")
    ap.add_argument("--no-commit", action="store_true", help="run the tools and the check, commit nothing")
    ap.add_argument("--push", action="store_true", help="push master to origin after committing")
    args = ap.parse_args()
    if not args.no_commit and not args.message:
        ap.error("give a commit message with -m, or use --no-commit")

    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch != "master":
        sys.exit(f"This is branch {branch}. Lore is submitted from master only.")

    for i, (title, cmd, blocking) in enumerate(STEPS, 1):
        print(f"\n== {i}. {title} ==", flush=True)
        r = run([PY, os.path.join(HERE, cmd[0]), *cmd[1:]])
        if r.returncode and blocking:
            sys.exit(f"Stopped: {title} failed.")

    print(f"\n== {len(STEPS) + 1}. Vault check ==", flush=True)
    r = run([PY, os.path.join(HERE, "check_vault.py"), "--github"], capture_output=True)
    errors = [l for l in r.stdout.splitlines() if l.startswith("::error")]
    warnings = sum(1 for l in r.stdout.splitlines() if l.startswith("::warning"))
    for l in errors:
        meta, msg = l[len("::error "):].split("::", 1)
        f = dict(p.split("=", 1) for p in meta.split(","))
        print(f"  {f.get('file', '')}: {f.get('title', '')}: {msg}".replace("%0A", " ").replace("%25", "%"))
    print(f"  {len(errors)} errors, {warnings} warnings (links to notes not written yet)")
    if r.returncode:
        sys.exit("Stopped: fix the errors above, then submit again.")

    if args.no_commit:
        print("\nTools and check done. Nothing committed (--no-commit).")
        return
    git("add", "-A")
    if not git("status", "--porcelain"):
        print("\nNothing changed, nothing to commit.")
    else:
        print(f"\n== {len(STEPS) + 2}. Commit ==")
        print(git("commit", "-q", "-m", args.message) or git("log", "-1", "--oneline"))
    if args.push:
        print(f"\n== {len(STEPS) + 3}. Push ==")
        r = run(["git", "push", "origin", "master"])
        if r.returncode:
            sys.exit("Push failed: the commit is kept locally.")
    print("\nSubmitted.")


if __name__ == "__main__":
    main()
