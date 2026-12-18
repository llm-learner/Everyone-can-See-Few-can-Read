#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rule-identification detector (best-effort reconstruction).

The "states the rule" column of paper Table 4 `tab:rule` comes from a
"window detector": an item counts as identified only if, within a single line
(within one sentence break, no more than about 40 characters), both an
"initial/onset/consonant/声母" term and a
"deletion/strip/remove/drop/omit/删/去掉" term co-occur. The original
detector's source code was not preserved; this file is an approximate
reconstruction following the paper's description.

Comparison against the paper (E2, 96 items/model):

    model             script  paper  diff
    gemini-4-neon     93     93     0
    kimi-k3.1-pro     49     49     0
    deepseek-v4.1     21     21     0
    qwen4-max         59     60    -1
    glm-5.3        14     15    -1
    claude-opus-5-5   56     59    -3
    gpt-6.2-sol       22     31    -9
    gpt-6.2-astra     14     30   -16
    grok-4.7           6     25   -19

The discrepancies concentrate on the three reasoning models: they write
"the initial was deleted" in their chain of thought rather than in the final
answer, and the original detector evidently also scanned the chain of
thought, but with a tighter window. So tab:rule can only be verified to the
extent that "the first six models agree and the last three run low"; it
cannot be reproduced cell by cell.

Usage:
    python3 rule_detect.py ../../results_v2.jsonl
"""
import json, re, sys

DEL = r"(strip|delet|remov|drop|omit|删|去掉|去除|缺少)"
INI = r"(initial|onset|consonant|声母|辅音)"
PAT = re.compile(INI + r"[^.\n]{0,40}?" + DEL + "|" + DEL + r"[^.\n]{0,40}?" + INI, re.I)

def detect(text):
    return bool(PAT.search(text or ""))

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "results_v2.jsonl"
    from collections import defaultdict
    hit, tot = defaultdict(int), defaultdict(int)
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        m = r.get("model_requested")
        tot[m] += 1
        hit[m] += detect(r.get("response"))
    for m in sorted(tot):
        print(f"{m:24s} {hit[m]:3d}/{tot[m]}")
