#!/usr/bin/env python3
"""Appraise the shape of a piece of prose. See SKILL.md beside this file.

    python appraise.py draft.md                     # shape: rhythm, openings, chains of "and"
    python appraise.py draft.md --surprise          # also how predictable each sentence is
    python appraise.py draft.md --section "The first spring"
    python appraise.py draft.md --map draft.map     # also tempo and tension, from a reader's notes
    python appraise.py a.md b.md --table            # numbers only, side by side

What it points at is set in rules.toml. A map has a line for each paragraph:
    mode | story time | tension 0-5 | what the reader is waiting to learn (blank if nothing)
Shape needs only Python. --surprise needs `pip install onnxruntime tokenizers numpy` and downloads GPT-2
(about 125 MB) to ~/.cache/prose once. The draft itself is never sent anywhere.
"""
import argparse
import math
import re
import statistics as st
import sys
import tomllib
import urllib.request
from pathlib import Path

MODEL = "https://huggingface.co/Xenova/gpt2/resolve/main/"
CACHE = Path.home() / ".cache" / "prose"

PRONOUNS = "i he she it they we you his her their its this that these those there".split()
ARTICLES = "the a an one some every each no".split()
SUBORD = ("because though although as until till while when whenever where wherever since unless if before after "
          "which who whom whose whether than lest").split()

TURN = ("but yet however though although because so instead even still only except unless rather anyway nevertheless "
        "perhaps maybe surely").split()
MIND = ("thought think knew know known wondered wonder felt feel feeling hoped hope feared afraid wanted want wished wish "
        "believed remembered remember forgot supposed suppose seemed seem meant mean would could should might must ought "
        "decided realised understood sure certain doubt expected imagined liked loved hated ashamed proud glad sorry worse "
        "better").split()
NOT_A_VERB = set(PRONOUNS + ARTICLES + ("not nobody none nothing if when then so in on at by for with all what how who "
                                        "perhaps now only never").split())
NUMBERS = re.compile(r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty"
                     r"|seventy|eighty|ninety|hundred|thousand|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\w+tieth)"
                     r"(-\w+)?\b", re.I)
COMPARE = re.compile(r"\b(as if|as though|like an?|than|as \w+ as)\b", re.I)

# Tenth and ninetieth percentile of 700-word passages with little dialogue. "Modern" is Brandon Sanderson's Warbreaker
# (five chapters); "older" is Hardy, Dunsany, Mirrlees, MacDonald, Grahame and George Eliot (eight books).
REFERENCE = {
    "mean length": ("10.7 to 13.4", "18 to 34"),
    "spread of length": ("6.1 to 7.7", "11.2 to 19.7"),
    "longest": ("26 to 37", "48 to 97"),
    "under 8 words %": ("20 to 40", "0.0 to 19.5"),
    "over 35 words %": ("0.0 to 1.6", "7 to 35"),
    "same length as last %": ("28 to 51", "14 to 29"),
    "subject first %": ("48 to 63", "32 to 63"),
    "longest subject run": ("4.0 to 8.0", "2.0 to 6.0"),
    "'and' per 100 words": ("1.1 to 2.4", "2.1 to 6.6"),
    "chains (2+ and) %": ("0.0 to 4.8", "7 to 47"),
    "tacked-on ending %": ("0.0 to 3.2", "0.0 to 10.0"),
    "exact amounts": ("1.0 to 5.0", "0.0 to 5.0"),
    "subordinate per 100": ("1.5 to 3.9", "1.9 to 4.1"),
    "different words /100": ("73 to 77", "68 to 76"),
    "plain report %": ("24 to 45", "13 to 33"),
    "a turn (but, so) %": ("14 to 28", "18 to 47"),
    "bits per token": ("5.3 to 5.6", "5.4 to 6.4"),
    "spread between sentences": ("1.0 to 1.2", "0.7 to 1.0"),
    "surprising tokens %": ("18 to 20", "18 to 26"),
}


def clean(text):
    """The prose of a note: no frontmatter, headings, callouts, quotes' markers or link brackets."""
    text = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", text, flags=re.S)
    text = re.sub(r"%%.*?%%|<!--.*?-->|!\[\[.*?\]\]", "", text, flags=re.S)
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    lines = [re.sub(r"^> ?", "", x) for x in text.splitlines() if not re.match(r"\s*(#|\||[-*] |> ?\[!)", x)]
    text = re.sub(r"[*_`]", "", "\n".join(lines)).replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def section(text, name):
    m = re.search(r"^(#+)\s*" + re.escape(name) + r"\s*$", text, re.M | re.I)
    if not m:
        sys.exit(f'No heading called "{name}"')
    rest = text[m.end():]
    stop = re.search(r"^#{1,%d}\s" % len(m[1]), rest, re.M)
    return rest[: stop.start()] if stop else rest


def sentences(text):
    """(paragraph number, sentence) pairs."""
    out = []
    for n, para in enumerate(re.split(r"\n\s*\n", text)):
        para = " ".join(para.split())
        para = re.sub(r"\b(Mr|Mrs|Dr|St)\.", r"\1", para)
        out += [(n, s) for s in re.split(r"(?<=[.!?])[\"')]*\s+(?=[\"'(]?[A-Z])", para) if re.search(r"\w", s)]
    return out


def words(s):
    return re.findall(r"[A-Za-z]+(?:['-][A-Za-z]+)*", s)


def opening(s, names):
    """How a sentence starts: 'subject' (He, The clerk, Hob), or something else that has to be waited for."""
    w = words(s)
    first = w[0].lower() if w else ""
    if first in PRONOUNS or first in ARTICLES or (w and w[0] in names):
        return "subject"
    return "other"


def names_in(sents):
    """Capitalised words seen inside sentences, so a name can be told from an ordinary first word."""
    return {x for _, s in sents for x in re.findall(r"(?<=[a-z,;] )([A-Z][a-z]+)", s)}


def plain_report(s, names):
    """Starts with who did it, and only says what happened: no turn, no mind at work, no comparison."""
    w = {x.lower() for x in words(s)}
    return opening(s, names) == "subject" and not (w & set(TURN) or w & set(MIND) or "?" in s or COMPARE.search(s))


def tail(s):
    """Ends on a short ", and went back for them twice": a second action hung on after the sentence has landed."""
    if re.search(r", so that [^,;:]+[.!?\"']*$", s):  # the reason, given after the moment has made it plain
        return True
    m = re.search(r", and ([^,;:]+)[.!?\"']*$", s)
    w = words(m[1]) if m else []
    return bool(w) and len(w) <= 9 and w[0].islower() and w[0] not in NOT_A_VERB and s.count(",") < 3


def features(sents):
    names = names_in(sents)
    lens = [len(words(s)) for _, s in sents]
    total = sum(lens)
    kinds = [opening(s, names) for _, s in sents]
    ands = [len(re.findall(r"\band\b", s, re.I)) for _, s in sents]
    subs = sum(1 for _, s in sents for w in words(s) if w.lower() in SUBORD)
    run = best = 0
    for k in kinds:
        run = run + 1 if k == "subject" else 0
        best = max(best, run)
    near = sum(abs(a - b) <= 4 for a, b in zip(lens, lens[1:])) / max(1, len(lens) - 1)
    toks = [w.lower() for _, s in sents for w in words(s)]
    win = [len(set(toks[i:i + 100])) for i in range(0, max(1, len(toks) - 99), 10)]
    return {
        "words": total,
        "mean length": total / len(lens),
        "spread of length": st.pstdev(lens),
        "longest": max(lens),
        "under 8 words %": 100 * sum(x < 8 for x in lens) / len(lens),
        "over 35 words %": 100 * sum(x > 35 for x in lens) / len(lens),
        "same length as last %": 100 * near,
        "subject first %": 100 * kinds.count("subject") / len(kinds),
        "longest subject run": best,
        "'and' per 100 words": 100 * sum(ands) / total,
        "chains (2+ and) %": 100 * sum(a >= 2 for a in ands) / len(ands),
        "tacked-on ending %": 100 * sum(tail(s) for _, s in sents) / len(sents),
        "exact amounts": sum(len(NUMBERS.findall(s)) for _, s in sents),
        "subordinate per 100": 100 * subs / total,
        "different words /100": st.mean(win),
        "plain report %": 100 * sum(plain_report(s, names) for _, s in sents) / len(sents),
        "a turn (but, so) %": 100 * sum(bool({w.lower() for w in words(s)} & set(TURN)) for _, s in sents) / len(sents),
    }


def surprise(text):
    """Bits per token from GPT-2, with each token's place in the text."""
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError:
        sys.exit("--surprise needs: pip install onnxruntime tokenizers numpy")
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url in (("tokenizer.json", "tokenizer.json"), ("gpt2.onnx", "onnx/decoder_model_quantized.onnx")):
        if not (CACHE / name).exists():
            part = CACHE / (name + ".part")
            urllib.request.urlretrieve(MODEL + url, part)
            part.rename(CACHE / name)
    tok = Tokenizer.from_file(str(CACHE / "tokenizer.json"))
    tok = tok.compile() if hasattr(tok, "compile") else tok  # tokenizers 1.0 and later
    codes = list(tok.encode(text).ids)
    net = ort.InferenceSession(str(CACHE / "gpt2.onnx"))
    ids, bits = [50256] + codes, []
    size, keep = 768, 256  # each window repeats `keep` tokens, so no word is judged without its context
    start = 0
    while len(bits) < len(ids) - 1:
        part = np.array([ids[start:start + size]], dtype=np.int64)
        logits = net.run(["logits"], {"input_ids": part, "attention_mask": np.ones_like(part)})[0][0]
        logits = logits - logits.max(-1, keepdims=True)
        logp = logits - np.log(np.exp(logits).sum(-1, keepdims=True))
        got = [-logp[i, part[0, i + 1]] / math.log(2) for i in range(part.shape[1] - 1)]
        bits += got[len(bits) - start:]
        start += size - keep
    places, at = [], 0
    for c in codes:  # GPT-2 writes each byte of the text as one character of the token
        size = len(tok.id_to_token(c))
        places.append((at, at + size))
        at += size
    return list(zip(places, map(float, bits)))


def per_sentence_bits(sents):
    text, spans = "", []
    last = None
    for n, s in sents:
        text += "" if last is None else (" " if n == last else "\n\n")
        spans.append((len(text.encode()), len((text + s).encode())))
        text += s
        last = n
    scored = surprise(text)
    return [[b for (a, z), b in scored if a < hi and z > lo] for lo, hi in spans]


def bit_features(bits):
    flat = [b for s in bits for b in s]
    means = [st.mean(s) for s in bits if len(s) >= 5]
    return {
        "bits per token": st.mean(flat),
        "spread between sentences": st.pstdev(means),
        "surprising tokens %": 100 * sum(b > 9 for b in flat) / len(flat),
    }


def runs(marks, least):
    """(start, end) of every stretch of at least `least` true marks; end is included."""
    out, start = [], None
    for i, m in enumerate(list(marks) + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            if i - start >= least:
                out.append((start, i - 1))
            start = None
    return out


def flags(sents, bits, rules):
    """(first sentence, last sentence, rule name): each rule looks at a sentence among its neighbours."""
    names, out = names_in(sents), []
    lens = [len(words(s)) for _, s in sents]
    ands = [len(re.findall(r"\band\b", s, re.I)) for _, s in sents]

    def on(name):
        return rules.get(name, {}).get("on", False) and rules[name]

    if r := on("facts_in_a_row"):
        out += [(a, b, "facts_in_a_row") for a, b in runs([plain_report(s, names) for _, s in sents], r["run"])]
    if r := on("same_opening"):
        out += [(a, b, "same_opening") for a, b in runs([opening(s, names) == "subject" for _, s in sents], r["run"])]
    if r := on("and_chain"):
        for i, a in enumerate(ands):
            near = any(x >= r["ands"] for x in ands[max(0, i - r["within"]):i])
            if a >= r["always"] or (a >= r["ands"] and near):
                out.append((i, i, "and_chain"))
    if on("tacked_on"):
        out += [(i, i, "tacked_on") for i, (_, s) in enumerate(sents) if tail(s)]
    if on("exact_amount"):
        out += [(i, i, "exact_amount") for i, (_, s) in enumerate(sents) if NUMBERS.search(s)]
    if r := on("same_length"):
        i = 0
        while i < len(lens):
            j = i
            while j + 1 < len(lens) and max(lens[i:j + 2]) - min(lens[i:j + 2]) <= r["near"]:
                j += 1
            if j - i + 1 >= r["run"]:
                out.append((i, j, "same_length"))
            i = j + 1 if j > i else i + 1
    if bits and (r := on("flat")):
        m = [st.mean(b) for b in bits]
        low = [m[i] < r["bits"] and st.mean(m[max(0, i - 1):i + 2]) < r["bits"] for i in range(len(m))]
        out += [(a, b, "flat") for a, b in runs(low, 1)]
    if r := on("short_endings"):
        # a paragraph of one sentence is mostly somebody talking, so only longer ones count
        ends = [i for i, (n, _) in enumerate(sents)
                if i and sents[i - 1][0] == n and (i + 1 == len(sents) or sents[i + 1][0] != n)]
        out += [(ends[a], ends[b], "short_endings") for a, b in runs([lens[i] <= r["words"] for i in ends], r["run"])]
    return sorted(out)


def read_map(path, paras):
    rows = [[c.strip() for c in x.split("|")] for x in Path(path).read_text(encoding="utf-8").splitlines()
            if x.strip() and not x.startswith("#")]
    if len(rows) != paras or any(len(r) != 4 for r in rows):
        sys.exit(f"{path}: needs {paras} lines, one a paragraph, each: mode | story time | tension 0-5 | open question")
    return [(m.lower(), t, int(x), q) for m, t, x, q in rows]


def show_map(sents, plan, rules):
    order = sorted({n for n, _ in sents})
    size = {n: sum(len(words(s)) for m, s in sents if m == n) for n in order}
    print("\nTempo and tension, a paragraph at a time\n")
    print(f"{'':>4s} {'mode':9s}{'story time':14s}{'words':>5s}  tension")
    for i, (n, (mode, time, x, q)) in enumerate(zip(order, plan), 1):
        print(f"{i:4d} {mode:9s}{time:14s}{size[n]:5d}  {'#' * x:5s}  {q or '-'}")

    def on(name):
        return rules.get(name, {}).get("on", False) and rules[name]

    out, mode = [], [p[0] for p in plan]
    if r := on("left_too_soon"):
        for a, b in runs([m == "scene" for m in mode], 1):
            if a > 0 and b < len(mode) - 1 and sum(size[order[i]] for i in range(a, b + 1)) < r["words"]:
                out.append((a, b, "left_too_soon"))
    if r := on("summary_run"):
        out += [(a, b, "summary_run") for a, b in runs([m == "summary" for m in mode], r["run"])]
    if r := on("level_tension"):
        i = 0
        while i < len(plan):
            j = i
            while j + 1 < len(plan) and plan[j + 1][2] == plan[i][2]:
                j += 1
            if j - i + 1 >= r["run"]:
                out.append((i, j, "level_tension"))
            i = j + 1
    if on("nothing_open"):
        out += [(a, b, "nothing_open") for a, b in runs([not p[3] for p in plan[:-1]], 1)]
    print()
    for a, b, k in sorted(out):
        print(f"  paragraph {a + 1}{f' to {b + 1}' if b > a else ''}: {rules[k]['say']}")
    if not out:
        print("  nothing flagged")


def report(sents, bits, rules):
    names, para = names_in(sents), None
    print("\nEach sentence: number, words, opening (S = subject first), '&' for each 'and'" + (", bits" if bits else ""))
    for i, (n, s) in enumerate(sents):
        if n != para:
            print()
            para = n
        c = len(words(s))
        mark = "S" if opening(s, names) == "subject" else "."
        extra = f"{st.mean(bits[i]):5.1f}" if bits else ""
        print(f"{i + 1:4d}{c:4d} {mark} {'&' * len(re.findall(r'\b[Aa]nd\b', s)):4s}{extra} {'=' * min(c, 40):40s} {s[:70]}")
    print("\nWorth another look\n")
    found = flags(sents, bits, rules)
    for a, b, k in found:
        print(f"  {a + 1}{f' to {b + 1}' if b > a else ''}: {rules[k]['say']}")
        print(f'      "{sents[a][1][:100]}"')
    if not found:
        print("  nothing flagged")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--section", help="only the text under this heading")
    ap.add_argument("--surprise", action="store_true", help="score each sentence with GPT-2 as well")
    ap.add_argument("--map", help="a reader's notes on each paragraph, for tempo and tension (one file at a time)")
    ap.add_argument("--table", action="store_true", help="numbers only")
    args = ap.parse_args()
    if args.map and len(args.files) > 1:
        ap.error("--map goes with one file")
    rules = tomllib.loads((Path(__file__).parent / "rules.toml").read_text(encoding="utf-8"))
    cols = []
    for f in args.files:
        text = Path(f).read_text(encoding="utf-8")
        sents = sentences(clean(section(text, args.section) if args.section else text))
        if not sents:
            sys.exit(f"{f}: no prose found")
        bits = per_sentence_bits(sents) if args.surprise else None
        cols.append((Path(f).stem[:12], {**features(sents), **(bit_features(bits) if bits else {})}))
        if not args.table:
            report(sents, bits, rules)
        if args.map:
            show_map(sents, read_map(args.map, len({n for n, _ in sents})), rules)
    print("\n" + " " * 26 + "".join(f"{n:>13s}" for n, _ in cols) + f"{'modern':>14s}{'older':>14s}")
    for k in cols[0][1]:
        ref = "".join(f"{x:>14s}" for x in REFERENCE.get(k, ("", "")))
        print(f"{k:26s}" + "".join(f"{c[k]:13.1f}" for _, c in cols) + ref)


if __name__ == "__main__":
    main()
