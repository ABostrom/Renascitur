"""Make sure maps/renascita.json still parses (the GitHub check does the same)."""
import json, os

NAME = "Map data parses"
STAGE = "check"
ORDER = 10


def run(ctx):
    try:
        with open(os.path.join(ctx.root, "maps", "renascita.json"), encoding="utf-8") as f:
            json.load(f)
    except ValueError as e:
        print(f"  maps/renascita.json: {e}")
        return False
    print("  maps/renascita.json is valid")
    return True
