"""The submit tool: run every vault step in order, then commit (and push).

    python scripts/submit.py -m "feat(pyrosia): add Ashgatar"     # every step, then commit
    python scripts/submit.py -m "..." --push                       # ...and push master to origin
    python scripts/submit.py --no-commit                           # every step up to the check, commit nothing
    python scripts/submit.py --list                                # the steps, in order
    python scripts/submit.py --only place_maps vault_check         # just these steps
    python scripts/submit.py -m "..." --skip map_report            # all but these

Steps are plug-ins: one file each in scripts/steps/. They run stage by stage, in this order:

    build    make or update content (notes, lists, generated pages)
    views    redraw what's derived from content (World Map, place page maps, the editor's list)
    report   tell you things; never stops the submit
    check    stops the submit if anything is wrong
    submit   commit, then push

To add a step, copy scripts/steps/_example.py to a new name without the underscore and fill it in.
To switch one off, set ENABLED = False in it, or start its file name with an underscore.
"""
from __future__ import annotations
import argparse, importlib.util, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STEPS_DIR = os.path.join(HERE, "steps")
STAGES = ["build", "views", "report", "check", "submit"]


class Context:
    """What a step gets: where the vault is, the options, and helpers to run things."""

    def __init__(self, args):
        self.root = ROOT
        self.scripts = HERE
        self.message = args.message
        self.push = args.push
        self.commit = not args.no_commit
        self.notes = []  # lines a step wants shown in the summary at the end

    def run(self, *cmd, capture=False):
        """Run a command in the vault root. Returns the CompletedProcess."""
        return subprocess.run(list(cmd), cwd=ROOT, text=True, encoding="utf-8", errors="replace",
                              capture_output=capture)

    def script(self, name, *args, capture=False):
        """Run one of the scripts in scripts/ with this Python."""
        return self.run(sys.executable, os.path.join(HERE, name), *args, capture=capture)

    def git(self, *args):
        return self.run("git", *args, capture=True)


class Step:
    def __init__(self, path):
        self.key = os.path.splitext(os.path.basename(path))[0].lstrip("_").split("_", 1)[-1]
        spec = importlib.util.spec_from_file_location(f"step_{self.key}", path)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.file = os.path.basename(path)
        self.name = getattr(self.mod, "NAME", self.key)
        self.stage = getattr(self.mod, "STAGE", "build")
        self.order = getattr(self.mod, "ORDER", 50)
        self.blocking = getattr(self.mod, "BLOCKING", self.stage != "report")
        self.enabled = getattr(self.mod, "ENABLED", True) and not self.file.startswith("_")
        self.about = (self.mod.__doc__ or "").strip().splitlines()[0] if self.mod.__doc__ else ""
        if self.stage not in STAGES:
            sys.exit(f"{self.file}: STAGE must be one of {', '.join(STAGES)}, not {self.stage!r}")
        if not callable(getattr(self.mod, "run", None)):
            sys.exit(f"{self.file}: a step needs a run(ctx) function")


def load_steps():
    steps = [Step(os.path.join(STEPS_DIR, f)) for f in sorted(os.listdir(STEPS_DIR))
             if f.endswith(".py") and f != "_example.py"]
    return sorted(steps, key=lambda s: (STAGES.index(s.stage), s.order, s.file))


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-m", "--message", help="commit message, e.g. feat(geography): place the Ashen Range")
    ap.add_argument("--no-commit", action="store_true", help="run the steps up to the check, commit nothing")
    ap.add_argument("--push", action="store_true", help="push master to origin after committing")
    ap.add_argument("--list", action="store_true", help="list the steps and stop")
    ap.add_argument("--only", nargs="+", metavar="STEP", help="run only these steps")
    ap.add_argument("--skip", nargs="+", metavar="STEP", default=[], help="leave these steps out")
    args = ap.parse_args()
    steps = load_steps()

    if args.list:
        for st in steps:
            state = "" if st.enabled else "  (off)"
            print(f"  {st.stage:<7} {st.key:<16} {st.name}{state}")
            if st.about:
                print(f"  {'':<7} {'':<16} {st.about}")
        return

    known = {s.key for s in steps}
    for k in (args.only or []) + args.skip:
        if k not in known:
            sys.exit(f"No step called {k}. Steps: {', '.join(sorted(known))}")
    if not args.no_commit and not args.message and not args.only:
        ap.error("give a commit message with -m, or use --no-commit")

    ctx = Context(args)
    branch = ctx.git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != "master":
        sys.exit(f"This is branch {branch}. Lore is submitted from master only.")

    results = []
    for i, st in enumerate(steps, 1):
        why = None
        if not st.enabled:
            why = "off"
        elif args.only and st.key not in args.only:
            why = "not asked for"
        elif st.key in args.skip:
            why = "skipped"
        elif st.stage == "submit" and not ctx.commit:
            why = "--no-commit"
        if why:
            results.append((st, "skip", why, 0))
            continue
        print(f"\n== {st.stage}: {st.name} ==", flush=True)
        t = time.time()
        try:
            ok = st.mod.run(ctx)
        except Exception as e:  # a broken step reports, it doesn't crash the rest of the summary
            print(f"  {type(e).__name__}: {e}")
            ok = False
        ok = ok is not False
        results.append((st, "ok" if ok else "FAILED", "", time.time() - t))
        if not ok and st.blocking:
            summary(results, steps[i:])
            sys.exit(f"\nStopped at '{st.name}'. Fix it, then submit again.")
    summary(results, [])
    for line in ctx.notes:
        print(line)


def summary(results, rest):
    print("\n== Summary ==")
    for st, state, why, secs in results:
        extra = f" ({why})" if why else (f" {secs:.1f}s" if state != "skip" else "")
        print(f"  {state:<6} {st.stage:<7} {st.name}{extra}")
    for st in rest:
        print(f"  {'-':<6} {st.stage:<7} {st.name} (not reached)")


if __name__ == "__main__":
    main()
