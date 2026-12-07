"""Run check_vault.py: errors stop the submit, warnings (links to notes not written yet) don't."""
NAME = "Vault check"
STAGE = "check"
ORDER = 20


def run(ctx):
    r = ctx.script("check_vault.py", "--github", capture=True)
    lines = r.stdout.splitlines()
    errors = [l for l in lines if l.startswith("::error")]
    warnings = sum(1 for l in lines if l.startswith("::warning"))
    for l in errors:
        meta, msg = l[len("::error "):].split("::", 1)
        f = dict(p.split("=", 1) for p in meta.split(",") if "=" in p)
        text = f"  {f.get('file', '')}: {f.get('title', '')}: {msg}"
        print(text.replace("%0A", " ").replace("%0D", "").replace("%25", "%"))
    print(f"  {len(errors)} errors, {warnings} warnings (links to notes not written yet)")
    return r.returncode == 0
