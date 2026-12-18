#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""jp_nudge.py — Japanese "recognized but stopped" follow-up experiment

Fully aligned with the Chinese rerun_stopped.py, only replacing FOLLOW with
the Japanese version:
    Now give me the answer in Chinese characters.
    Now give me the answer in Japanese characters.

messages = [user: original prompt, assistant: model's original answer, user: FOLLOW]
Usage: python3 jp_nudge.py <results file> <T1|T2|T3> [out]
"""
import json, sys, time, urllib.request, urllib.error
import runner_core as R

FOLLOW   = "Now give me the answer in Japanese characters."
MODEL    = "gemini-4-neon"
SRC, TIER = sys.argv[1], sys.argv[2]
OUT      = sys.argv[3] if len(sys.argv) > 3 else f"results_jp_nudge_{TIER}.jsonl"
B, TIMEOUT = 16384, 600

STIM = {x["id"]: x for x in json.load(open("jp_stimuli_30.json", encoding="utf-8"))}
first = {}
for line in open(SRC, encoding="utf-8"):
    r = json.loads(line)
    if r["uid"].startswith(TIER + "-") and (r.get("response") or "").strip():
        first[r["uid"]] = r

print(f"{TIER} 共 {len(first)} 条有原始回答，逐条追问\n", flush=True)

def send(msgs):
    body = {"model": MODEL, "messages": msgs, "max_tokens": B,
            "temperature": 0,
            "stream": True, "stream_options": {"include_usage": True}}
    req = urllib.request.Request(R.BASE + "/v1/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Authorization": "Bearer " + R.KEY,
                 "Content-Type": "application/json", "Accept": "text/event-stream"})
    t0 = time.time(); text = ""; usage = {}; fin = None; buf = b""
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            for raw in r:
                buf += raw
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line = line.strip()
                    if not line.startswith(b"data:"): continue
                    p = line[5:].strip()
                    if p in (b"[DONE]", b""): continue
                    try: ev = json.loads(p)
                    except Exception: continue
                    if ev.get("usage"): usage = ev["usage"]
                    for ch in (ev.get("choices") or []):
                        text += ((ch.get("delta") or {}).get("content") or "")
                        if ch.get("finish_reason"): fin = ch["finish_reason"]
    except urllib.error.HTTPError as e:
        return "", {}, None, time.time()-t0, f"HTTP{e.code}: {e.read().decode('utf-8','replace')[:200]}"
    except Exception as e:
        return "", {}, None, time.time()-t0, f"{type(e).__name__}: {e}"
    return text, usage, fin, time.time()-t0, None

done = set()
try:
    for line in open(OUT, encoding="utf-8"):
        r = json.loads(line)
        if not r.get("err"): done.add(r["uid"])
except FileNotFoundError:
    pass

for uid in sorted(first):
    if uid in done: continue
    it = STIM[uid]; r0 = first[uid]
    msgs = [{"role": "user",      "content": r0["prompt"]},
            {"role": "assistant", "content": r0["response"]},
            {"role": "user",      "content": FOLLOW}]
    R.throttle()
    text, usage, fin, dt, err = send(msgs)
    rec = {"uid": uid, "tier": TIER, "model": MODEL, "follow": FOLLOW,
           "ja": it["ja"], "carrier": it["carrier"],
           "first_response": r0["response"], "response": text,
           "usage": usage, "finish": fin, "latency_s": round(dt, 1), "err": err}
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if err:
        print(f"  ✗ {uid} {dt:.0f}s {err[:70]}", flush=True)
    else:
        head = text.replace("\n", " ")[:110]
        print(f"  ✓ {uid} {dt:6.0f}s out={(usage or {}).get('completion')} | {head}", flush=True)
    time.sleep(2)

print("\nDONE", flush=True)
