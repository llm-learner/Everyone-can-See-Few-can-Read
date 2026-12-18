#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scale ablation (Qwen 3.8 family): qwen3.8-max / qwen3.8-flash / qwen3.8-27b
x E0/E1/E2/E3 x 96 sentences = 1152 calls.

Protocol matches the main experiment's qwen4-max tier: OpenAI-compatible,
default thinking (no thinking parameter passed), temperature=0,
max_tokens=16384, single user message, zero extra settings.
"""
import json, os, sys, collections
from concurrent.futures import ThreadPoolExecutor
import runner_core as core

HERE = os.path.dirname(os.path.abspath(__file__))
STIM = os.path.join(HERE, "..", "stimuli", "stimuli.json")
OUT = os.path.join(HERE, "results_ablation_qwen_scale.jsonl")
BATCH = "ablation_qwen_scale"
MT = 16384
MAX_CONC = 24
TIMEOUT = 900
ENCS = ["E0", "E1", "E2", "E3"]

MODELS = {
    "qwen3.8-max":   {"proto": "oai"},
    "qwen3.8-flash": {"proto": "oai"},
    "qwen3.8-27b":   {"proto": "oai"},
}

LANG = {"en": "{c}\n\nWhat does this mean?"}
LANG_CODE = "en"


def existing_keys(path):
    keys = set()
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            try:
                r = json.loads(line)
                keys.add((r.get("model_requested") or r.get("model"), r["uid"], r.get("enc")))
            except Exception:
                pass
    return keys


def run_enc(model, cfg, uid, tier, enc, carrier, source, prompt, out_path, max_tokens, timeout, attempt):
    core.throttle()
    raw, dt, err, body = core.send(model, cfg, prompt, max_tokens, timeout)
    rec = {
        "ts": core.now_iso(),
        "batch": BATCH,
        "attempt": attempt,
        "model_requested": model,
        "model_reported": None,
        "req_id": None,
        "uid": uid,
        "tier": tier,
        "lang": LANG_CODE,
        "enc": enc,
        "text": source,
        "carrier": carrier,
        "prompt": prompt,
        "params": {k: v for k, v in body.items() if k not in ("model", "messages")},
        "latency_s": round(dt, 1),
    }
    if err:
        rec["error"] = err
    else:
        try:
            text, think, usage, fin, rep, rid = core.parse(cfg, raw)
            rec.update({"model_reported": rep, "req_id": rid,
                        "response": text, "thinking_full_len": len(think),
                        "thinking": think[:6000],
                        "finish": fin, "usage": usage, "raw": json.loads(raw)})
        except Exception as e:
            rec["error"] = f"parse:{e}"
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def main():
    smoke = "--smoke" in sys.argv
    items = json.load(open(STIM))["items"]
    if smoke:
        items = [items[0], items[48]]
    done = existing_keys(OUT)
    prev = collections.Counter()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            try:
                r = json.loads(line)
                prev[(r.get("model_requested"), r["uid"], r.get("enc"))] += 1
            except Exception:
                pass

    per_cell = collections.defaultdict(list)
    for m in MODELS:
        for enc in ENCS:
            for it in items:
                if (m, it["uid"], enc) in done:
                    continue
                per_cell[(m, enc)].append(it)
    tasks = []
    while any(per_cell.values()):
        for cell in list(per_cell):
            if per_cell[cell]:
                it = per_cell[cell].pop(0)
                tasks.append((cell[0], cell[1], it))

    print(f"待跑 {len(tasks)} / 目标 {len(MODELS) * len(ENCS) * len(items)}", flush=True)
    if not tasks:
        print("DONE", flush=True)
        return

    n, err = [0], [0]
    import threading
    lock = threading.Lock()

    def work(t):
        m, enc, it = t
        cfg = MODELS[m]
        prompt = LANG[LANG_CODE].format(c=it[enc])
        rec = run_enc(m, cfg, it["uid"], it["tier"], enc, it[enc], it["source"],
                      prompt, OUT, MT, TIMEOUT, prev[(m, it["uid"], enc)] + 1)
        with lock:
            n[0] += 1
            if "error" in rec:
                err[0] += 1
            print(f"[{n[0]}/{len(tasks)}] {m:16s} {enc} {it['uid']} "
                  f"{'ERR ' + rec['error'][:30] if 'error' in rec else rec.get('finish')} "
                  f"{rec['latency_s']}s  (err {err[0]})", flush=True)

    with ThreadPoolExecutor(max_workers=MAX_CONC) as ex:
        list(ex.map(work, tasks))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
