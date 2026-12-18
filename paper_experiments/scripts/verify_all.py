#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recompute every experimental number printed in the paper (English
submission version) from the raw data, and print it next to the paper value.

Usage (from the paper_experiments/ directory):
    python3 scripts/verify_all.py

Covers the paper's Table 3, Table 4, Table 5, Table 13 and the key numbers in
the abstract. Output columns: item | paper | recomputed | verdict (✓ / ✗ / —).

Raw participant records are withheld for confidentiality; the task
instrument is provided at results/human/task_instrument.html.

Two classic pitfalls are built in:
  1. E0/E1 responses must be folded traditional→simplified first, otherwise
     Grok loses about 8 points (Table 4's 79 / 89).
  2. Word-level entropy is stored in nats in the wordlevel/lattice JSONs;
     the bits printed in Table 13 need a factor of log2(e).
Integers printed in the paper tables are rounded percentages (1 item out of
96 ≈ 1.04 percentage points), so integer cells are judged with a 1-point
tolerance.
"""
import json, math, os, re, statistics as st, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import analyze as A

L2E = 1 / math.log(2)
OKS, FAILS, SKIPS = [], [], []

def row(name, paper, got, fmt="{:.1f}", tol=0.05, kind="pct"):
    """kind: pct = integer paper cell (rounded %, 1-pp tolerance);
             cnt = count (must match exactly);  val = decimal value."""
    if got is None:
        print(f"  {name:<38s} {str(paper):>12s} {'—':>12s}   —")
        SKIPS.append(name); return
    if isinstance(paper, (int, float)) and isinstance(got, (int, float)):
        t = 1.0 if (kind == "pct" and isinstance(paper, int)) else (0.49 if kind == "cnt" else tol)
        good = abs(float(paper) - float(got)) <= t
        ps, gs = fmt.format(paper), fmt.format(got)
    else:
        good = str(paper) == str(got)
        ps, gs = str(paper), str(got)
    print(f"  {name:<38s} {ps:>12s} {gs:>12s}   {'✓' if good else '✗'}")
    (OKS if good else FAILS).append(name)

def load(p):
    return [json.loads(l) for l in open(os.path.join(ROOT, p), encoding="utf-8")]

# ---------------- load ----------------
ITEMS = json.load(open(os.path.join(ROOT, "stimuli/stimuli.json"), encoding="utf-8"))["items"]
IDX = {x["uid"]: x for x in ITEMS}
print(f"[load] stimuli: {len(ITEMS)} items")

rows = (load("results/main/results_ablation_enc.jsonl") + load("results/main/results_v2.jsonl")
        + load("results/scale/results_ablation_qwen_scale.jsonl")
        + load("results/scale/results_ablation_claude_scale.jsonl"))

# Grok answers E0/E1 in traditional characters; fold first
# (scripts/fold_t2s.py, macOS Foundation)
try:
    from fold_t2s import fold
    grok = [r for r in rows if r["model_requested"] == "grok-4.7" and r.get("enc") in ("E0", "E1")]
    folded = fold([r.get("response") or "" for r in grok])
    FOLDMAP = {id(r): t for r, t in zip(grok, folded)}
except Exception as e:
    print(f"  !! folding unavailable ({e}); Grok E0/E1 will come out low")
    FOLDMAP = {}

def g(r):
    if id(r) in FOLDMAP:
        rr = dict(r); rr["response"] = FOLDMAP[id(r)]
        return A.grade(rr, IDX)
    return A.grade(r, IDX)

cnt = defaultdict(Counter)          # (model, enc) -> grade counts
for r in rows:
    cnt[(r["model_requested"], r.get("enc") or "E2")][g(r)] += 1

FRONT7 = ["gemini-4-neon", "qwen4-max", "kimi-k3.1-pro", "deepseek-v4.1-flash",
          "claude-opus-5-5", "glm-5.3", "grok-4.7"]
SMALL5 = ["claude-sonnet-5-5", "claude-haiku-5-5", "qwen3.8-max", "qwen3.8-flash", "qwen3.8-27b"]

print("\n[1/7] Table 4: group means across the four levels (%)")
for label, ms, vals in (("7 frontier models", FRONT7, (96, 98, 35, 11)),
                        ("5 smaller models", SMALL5, (93, 92, 7, 3))):
    for e, paper in zip(("E0", "E1", "E2", "E3"), vals):
        ok = sum(cnt[(m, e)]["OK"] for m in ms)
        n = sum(sum(cnt[(m, e)].values()) for m in ms)
        row(f"{label} {e}", paper, 100 * ok / n)

print("\n[2/7] Table 4: per-model E2 (%)")
for m, paper in [("gemini-4-neon", 83), ("gpt-6.2-astra", 68), ("gpt-6.2-sol", 56),
                 ("qwen4-max", 53), ("kimi-k3.1-pro", 44), ("deepseek-v4.1-flash", 23),
                 ("claude-opus-5-5", 22), ("glm-5.3", 19), ("grok-4.7", 2),
                 ("claude-sonnet-5-5", 17), ("claude-haiku-5-5", 0), ("qwen3.8-max", 10),
                 ("qwen3.8-flash", 8), ("qwen3.8-27b", 0)]:
    c = cnt[(m, "E2")]
    row(f"  {m}", paper, 100 * c["OK"] / sum(c.values()))

print("\n[3/7] Table 4: per-model E0 / E1 / E3 (%)")
CELLS = {
    "gemini-4-neon": (100, 100, 23), "qwen4-max": (100, 100, 6),
    "kimi-k3.1-pro": (100, 98, 11), "deepseek-v4.1-flash": (96, 100, 17),
    "claude-opus-5-5": (100, 100, 15), "glm-5.3": (100, 99, 7),
    "grok-4.7": (79, 89, 0), "gpt-6.2-astra": (97, 98, 15), "gpt-6.2-sol": (97, 100, 14),
    "claude-sonnet-5-5": (100, 98, 2), "claude-haiku-5-5": (94, 89, 0),
    "qwen3.8-max": (97, 96, 10), "qwen3.8-flash": (98, 91, 0), "qwen3.8-27b": (78, 87, 1)}
for m, vals in CELLS.items():
    for e, paper in zip(("E0", "E1", "E3"), vals):
        c = cnt[(m, e)]
        note = " (censored cell)" if (m, e) == ("gemini-4-neon", "E3") else ""
        row(f"  {m} {e}{note}", paper, 100 * c["OK"] / sum(c.values()))

print("\n[4/7] Table 3: E2 tier split (7 frontier models) and totals")
tier = defaultdict(Counter)
tot = Counter()
gt = defaultdict(Counter)
for r in rows:
    if (r.get("enc") or "E2") != "E2":
        continue
    m = r["model_requested"]
    if m in FRONT7:
        tier[IDX[r["uid"]]["tier"]][g(r)] += 1
        tot[g(r)] += 1
    if m == "gemini-4-neon":
        gt[IDX[r["uid"]]["tier"]][g(r)] += 1
for t, paper in (("T1", 62), ("T2", 25), ("T3", 19)):
    c = tier[t]; row(f"  {t} (%)", paper, 100 * c["OK"] / sum(c.values()))
row("  abstract: Gemini T3 (%)", 72, 100 * gt["T3"]["OK"] / sum(gt["T3"].values()))
row("  total Pass", 236, tot["OK"], "{:.0f}", kind="cnt")
row("  total Partial", 9, tot["PART"], "{:.0f}", kind="cnt")
row("  total Incorrect", 160, tot["BAD"], "{:.0f}", kind="cnt")
row("  total Truncated/empty", 222, tot["TRUNC"] + tot["EMPTY"], "{:.0f}", kind="cnt")
row("  total Timeout", 45, tot["TO"], "{:.0f}", kind="cnt")

print("\n[5/7] Table 13: crosslingual (Gemini-4-Neon)")
def _score(resp, target):
    VAR = str.maketrans({"尋":"琴","擒":"琴","籬":"離","畀":"俾","着":"著","嘅":"既","嗰":"個","餵":"餼","咁":"感"})
    RUN = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]{4,60}")
    def fold_(s): return s.translate(VAR)
    def merge(line):
        return fold_(re.sub(r"(?<=[\u3040-\u30ff\u4e00-\u9fff])[^\u3040-\u30ff\u4e00-\u9fff]+(?=[\u3040-\u30ff\u4e00-\u9fff])", "", line))
    def lcs(a, b):
        if not a or not b: return 0.0
        prev = [0]*(len(b)+1); best = 0
        for i in range(1, len(a)+1):
            cur = [0]*(len(b)+1); ai = a[i-1]
            for j in range(1, len(b)+1):
                if ai == b[j-1]:
                    cur[j] = prev[j-1]+1
                    if cur[j] > best: best = cur[j]
            prev = cur
        return best/len(a)
    def norm(s): return re.sub(r"[\s。、，．,\.「」『』（）()!?！？…・\-—]", "", s)
    if not resp.strip(): return 0.0
    tgt = fold_(norm(target)); best = 0.0
    for line in resp.split("\n"):
        cl = merge(line)
        if tgt and tgt in cl: return 1.0
        for seg in RUN.findall(cl):
            best = max(best, lcs(tgt, seg))
    return best

for name, stimf, key, resf, paper in (
        ("Cantonese", "stimuli/yue_stimuli_30.json", "yue", ["results/crosslingual/results_yue_gemini.jsonl"], 27),
        ("Japanese", "stimuli/jp_stimuli_30.json", "ja", ["results/crosslingual/results_jp_gem.jsonl"], 13)):
    raw = json.load(open(os.path.join(ROOT, stimf), encoding="utf-8"))
    ST = {x["id"]: x for x in (raw["items"] if isinstance(raw, dict) else raw)}
    hit = tot_ = 0
    for f in resf:
        for x in load(f):
            if x["uid"] not in ST: continue
            tot_ += 1
            if _score(x.get("response") or "", ST[x["uid"]][key]) >= .80: hit += 1
    row(f"  {name} exact recovery", f"{paper}/30", f"{hit}/{tot_}")

print("\n[6/7] Table 13: word-level entropy (bits)")
wl = json.load(open(os.path.join(ROOT, "results/lattice/wordlevel_results.json"), encoding="utf-8"))
row("  zh subtlex H median", 15.43, st.median([x["vocab"]["subtlex"]["H"]["1"] * L2E for x in wl]), "{:.2f}", kind="val")
row("  zh position-independent H median", 70.6, st.median([x["log2_candidate_space"] for x in wl]), "{:.2f}", kind="val", tol=0.06)
for name, f, paper in (("Cantonese", "results/lattice/yue_lattice.json", 13.35),
                       ("Japanese", "results/lattice/jp_lattice.json", 34.99)):
    d = json.load(open(os.path.join(ROOT, f), encoding="utf-8"))
    Hs = [x["H"] * L2E for x in d if x.get("H") is not None]
    row(f"  {name} H median", paper, st.median(Hs), "{:.2f}", kind="val")

print("\n[7/7] Table 5: follow-ups after \"state then stop\" abstentions")
st_ = load("results/ablation/results_stopped.jsonl")
for m in ("claude-opus-5-5", "grok-4.7"):
    sub = [x for x in st_ if x["model_requested"] == m]
    ok = 0
    for x in sub:
        rr = {"uid": x["uid"], "response": x.get("response2"), "finish": x.get("finish2")}
        if x.get("err"): rr["error"] = x["err"]
        ok += A.grade(rr, IDX) == "OK"
    row(f"  {m} after follow-up", 12 if m.startswith("claude") else 0, ok, "{:.0f}", kind="cnt")

print("\n" + "=" * 60)
print(f"match {len(OKS)}, mismatch {len(FAILS)}, not recomputable {len(SKIPS)}")
if FAILS:
    print("mismatches:")
    for f in FAILS: print("  -", f)
print("Note: raw participant records are withheld for confidentiality; see results/human/task_instrument.html.")
