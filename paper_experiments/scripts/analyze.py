#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Final scoring: edit-distance (Levenshtein) locally optimal matching.

Why not "character-set overlap": it would count enumerated candidate
characters as partially correct.
Why not "longest contiguous match": a single extra inserted character breaks
it in two, which over-penalizes.

Method: slide a window of length close to that of the source text over the
Han-character sequence of the answer, take the minimum edit distance, then
normalize by the source length.
"""
import json, sys, collections

def han(s):
    return [c for c in s if '\u4e00' <= c <= '\u9fff']

def lev(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

def best_edit(src, resp):
    """Minimum edit distance of the source text vs any same-length window of the answer"""
    n = len(src)
    if not n:
        return 0.0
    if not resp:
        return 1.0
    best = n
    for L in range(max(1, n - 3), n + 4):
        if L > len(resp):
            continue
        for s in range(0, len(resp) - L + 1):
            d = lev(src, resp[s:s + L])
            if d < best:
                best = d
                if best == 0:
                    return 0.0
    return best / n

def load(paths=("results_v2.jsonl",)):
    out = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out

def grade(r, idx, strict=True):
    if "error" in r:
        return "TO"
    resp = (r.get("response") or "").strip()
    trunc = r.get("finish") == "length"
    if not resp:
        return "TRUNC" if trunc else "EMPTY"
    src = han(idx[r["uid"]]["source"])
    d = best_edit(src, han(resp))
    if d <= 0.10:
        g = "OK"
    elif d <= 0.40:
        g = "PART"
    else:
        g = "BAD"
    return g

COLS = ["OK", "PART", "BAD", "TRUNC", "EMPTY", "TO"]
CN = {"OK": "OK", "PART": "PART", "BAD": "BAD", "TRUNC": "TRUNC", "EMPTY": "EMPTY", "TO": "T/O"}

def table(rows, idx, key="model_requested", title=""):
    tbl = collections.defaultdict(collections.Counter)
    for r in rows:
        tbl[r[key]][grade(r, idx)] += 1
    print(f"\n{title}")
    print(f"{'':22s}" + "".join(f"{CN[c]:>7}" for c in COLS) + f"{'total':>5}")
    print("-" * (22 + 7 * len(COLS) + 5))
    tot = collections.Counter()
    for k in sorted(tbl):
        d = tbl[k]; tot.update(d)
        print(f"{k:22s}" + "".join(f"{d[c]:7d}" for c in COLS) + f"{sum(d.values()):5d}")
    print("-" * (22 + 7 * len(COLS) + 5))
    print(f"{'total':22s}" + "".join(f"{tot[c]:7d}" for c in COLS) + f"{sum(tot.values()):5d}")
    return tbl

def main():
    idx = {x["uid"]: x for x in json.load(open("stimuli.json"))["items"]}
    rows = load()
    print(f"total records {len(rows)}")
    table(rows, idx, title="=== overall (9 models x 96 sentences) ===")
    for t in ("T1", "T2", "T3"):
        table([r for r in rows if r["tier"] == t], idx, title=f"=== {t} ===")

if __name__ == "__main__":
    main()
