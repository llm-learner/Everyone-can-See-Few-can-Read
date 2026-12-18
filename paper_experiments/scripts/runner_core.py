#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared request and recording module.

Key constraint: this module **does not modify the request body**.
- Request parameters are constructed only inside build_body(), byte-identical
  to the v1 scripts
- All added fields (req_id / model_reported / thinking_full_len / raw) are
  captured on the response side and never affect what gets sent out
"""
import json, os, time, datetime, threading, urllib.request, urllib.error

BASE = "https://your-api-gateway.example.com"
KEY = [l.split(':', 1)[1].strip()
       for l in open(os.path.expanduser("~/.llm_gateway/credentials.yaml"))
       if 'GATEWAY_ANTHROPIC_API_KEY' in l][0]

RPM = 60
_lock = threading.Lock()
_last = [0.0]

def throttle():
    with _lock:
        wait = _last[0] + (60.0 / RPM) - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()

def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")

def build_body(model, cfg, prompt, max_tokens):
    """Request-body construction.

    max_tokens is the **unified output budget B**: max_tokens for
    OpenAI/Google and Anthropic alike includes thinking tokens, so B is
    comparable across the three providers.
    Anthropic additionally requires max_tokens > budget_tokens, so the
    thinking budget is B minus a reserve, and the reserve is left for the
    final answer (otherwise the model finishes thinking but has no room
    left to write the answer).
    """
    if cfg["proto"] == "ant":
        reserve = cfg.get("reserve", 4096)
        budget = max_tokens - reserve
        return {"model": model, "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "thinking": {"type": "enabled", "budget_tokens": budget}}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": cfg.get("temperature", 0)}
    if cfg.get("effort"):
        body["reasoning_effort"] = cfg["effort"]
    if cfg.get("thinking"):
        body["thinking"] = {"type": "enabled"}
    return body

def send(model, cfg, prompt, max_tokens, timeout):
    url = BASE + ("/v1/messages" if cfg["proto"] == "ant" else "/v1/chat/completions")
    hdr = ({"x-api-key": KEY, "anthropic-version": "2023-06-01"} if cfg["proto"] == "ant"
           else {"Authorization": "Bearer " + KEY})
    hdr["Content-Type"] = "application/json"
    body = build_body(model, cfg, prompt, max_tokens)
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=hdr)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8"), time.time() - t0, None, body
    except urllib.error.HTTPError as e:
        return None, time.time() - t0, f"HTTP{e.code}: {e.read().decode('utf-8','replace')[:300]}", body
    except Exception as e:
        return None, time.time() - t0, f"{type(e).__name__}: {e}", body

def parse(cfg, raw):
    j = json.loads(raw)
    if cfg["proto"] == "ant":
        text = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
        think = "".join(b.get("thinking", "") for b in j.get("content", []) if b.get("type") == "thinking")
        u = j.get("usage", {}) or {}
        usage = {"prompt": u.get("input_tokens"), "completion": u.get("output_tokens"),
                 "reasoning": (u.get("output_tokens_details") or {}).get("thinking_tokens")}
        return text, think, usage, j.get("stop_reason"), j.get("model"), j.get("id")
    ch = j["choices"][0]; m = ch.get("message", {}) or {}
    u = j.get("usage", {}) or {}
    ctd = u.get("completion_tokens_details") or {}
    reasoning = ctd.get("reasoning_tokens") or u.get("reasoning_tokens")
    if reasoning is None and isinstance(ctd, dict):
        reasoning = ctd.get("reasoning_tokens")
    usage = {"prompt": u.get("prompt_tokens"), "completion": u.get("completion_tokens"),
             "reasoning": reasoning}
    return (m.get("content") or ""), (m.get("reasoning_content") or ""), usage, ch.get("finish_reason"), j.get("model"), j.get("id")

def existing_keys(paths):
    keys = []
    for p in paths:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
                keys.append((r.get("model_requested") or r.get("model"), r["uid"], r["lang"]))
            except Exception:
                pass
    return keys

def run_one(model, cfg, uid, tier, lang, prompt, stim, out_path, batch, max_tokens, timeout,
            attempt, thinking_keep=6000):
    throttle()
    raw, dt, err, body = send(model, cfg, prompt, max_tokens, timeout)
    rec = {
        "ts": now_iso(),
        "batch": batch,
        "attempt": attempt,
        "model_requested": model,
        "model_reported": None,
        "req_id": None,
        "uid": uid,
        "tier": tier,
        "lang": lang,
        "text": stim["source"],
        "carrier": stim["E2"],
        "prompt": prompt,
        "params": {k: v for k, v in body.items() if k not in ("model", "messages")},
        "latency_s": round(dt, 1),
    }
    if err:
        rec["error"] = err
    else:
        try:
            text, think, usage, fin, rep, rid = parse(cfg, raw)
            rec.update({"model_reported": rep, "req_id": rid,
                        "response": text, "thinking_full_len": len(think),
                        "thinking": think[:thinking_keep],
                        "finish": fin, "usage": usage, "raw": json.loads(raw)})
        except Exception as e:
            rec["error"] = f"parse:{e}"
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec
