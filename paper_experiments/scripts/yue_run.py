#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cantonese 30 items: cleaned-up request protocol + streaming concurrency
Protocol identical to Mandarin/Japanese: user = "{carrier}\n\nWhat does this mean?"
Usage: python3 yue_run.py <model> [workers] [tries]
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import runner_core as R

MODEL = sys.argv[1]
W     = int(sys.argv[2]) if len(sys.argv) > 2 else 10
TRIES = int(sys.argv[3]) if len(sys.argv) > 3 else 2
OUT   = f"results_yue_{MODEL.split('-')[0]}.jsonl"
CFG   = {"proto": "oai", "effort": "max"}
B, TIMEOUT = 16384, 900

items = {it["id"]: it for it in json.load(open("yue_stimuli_30.json", encoding="utf-8"))["items"]}
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding="utf-8"):
        try:
            r = json.loads(line)
            if not r.get("error"): done.add(r["uid"])
        except Exception: pass

def work(uid, attempt):
    it = items[uid]
    prompt = f"{it['carrier']}\n\nWhat does this mean?"
    return R.run_one_stream(MODEL, CFG, uid, it["tier"], "yue", prompt,
                            {"source": f"{it['yue']}（{it['zh']}）", "E2": it["carrier"]},
                            OUT, "yue_run", B, TIMEOUT, attempt)

todo = [u for u in sorted(items) if u not in done]
print(f"{MODEL}: 共 {len(items)} 条，待跑 {len(todo)}，并发 {W} → {OUT}", flush=True)
for attempt in range(1, TRIES + 1):
    if not todo: break
    print(f"\n--- 第 {attempt} 轮 ---", flush=True)
    still = []
    with ThreadPoolExecutor(max_workers=W) as ex:
        futs = {ex.submit(work, u, attempt): u for u in todo}
        for f in as_completed(futs):
            uid = futs[f]; rec = f.result(); it = items[uid]
            if rec.get("error"):
                print(f"  ✗ {uid} {rec['latency_s']}s {rec['error'][:70]}", flush=True)
                still.append(uid); continue
            u2 = rec.get("usage") or {}
            txt = (rec.get("response") or "").replace("\n", " ")
            print(f"  ✓ {uid} {it['syllables']:>2}音 {rec['latency_s']:>5.0f}s "
                  f"out={u2.get('completion')} fin={rec.get('finish')} "
                  f"{'【空】' if not txt else ''}{txt[:85]}", flush=True)
    todo = still
print(f"\nDONE 未成功: {todo or '无'}", flush=True)
