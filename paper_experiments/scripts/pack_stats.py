#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified scoring: Japanese + Cantonese; writes a statistics JSON"""
import json, re, glob, collections, math, os

CJK = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff]')
VAR = str.maketrans({"尋":"琴","擒":"琴","籬":"離","畀":"俾","着":"著","嘅":"既","嗰":"個","餵":"餼","咁":"感"})
def fold(s): return s.translate(VAR)
RUN = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff]{4,60}')

def merge(line):
    return fold(re.sub(r'(?<=[\u3040-\u30ff\u4e00-\u9fff])[^\u3040-\u30ff\u4e00-\u9fff]+'
                  r'(?=[\u3040-\u30ff\u4e00-\u9fff])', '', line))

def lcs(a, b):
    if not a or not b: return 0.0, ""
    prev = [0]*(len(b)+1); best = 0; bp = 0
    for i in range(1, len(a)+1):
        cur = [0]*(len(b)+1); ai = a[i-1]
        for j in range(1, len(b)+1):
            if ai == b[j-1]:
                cur[j] = prev[j-1]+1
                if cur[j] > best: best = cur[j]; bp = i
        prev = cur
    return best/len(a), a[bp-best:bp]

def norm(s):
    return re.sub(r'[\s。、，．,\.「」『』（）()!?！？…・\-—]', '', s)

def score(resp, target):
    if not resp.strip(): return 0.0, ""
    tgt = fold(norm(target))
    best, frag = 0.0, ""
    for line in resp.split("\n"):
        c = merge(line)
        if tgt and tgt in c: return 1.0, tgt
        for seg in RUN.findall(c):
            r, f = lcs(tgt, seg)
            if r > best: best, frag = r, f
    return best, frag

def vd(q): return "OK" if q >= .80 else ("PART" if q >= .40 else "FAIL")

# ---------- loading ----------
JP = {x["id"]: x for x in json.load(open("jp_stimuli_30.json", encoding="utf-8"))}
YU = {x["id"]: x for x in json.load(open("yue_stimuli_30.json", encoding="utf-8"))["items"]}

def load(path):
    out = {}
    if not os.path.exists(path): return out
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r.get("error"): continue
        m = r.get("model_requested") or r.get("model")
        out[(m, r["uid"])] = r
    return out

jpres = {}
for f in ("results_jp_gem.jsonl", "results_jp_ds.jsonl", "results_jp_glm.jsonl"):
    jpres.update(load(f))
yures = {}
for f in glob.glob("results_yue_*.jsonl"): yures.update(load(f))

def summarize(res, STIM, tkey):
    agg = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    meta = collections.defaultdict(lambda: {"lat": [], "out": [], "empty": 0})
    detail = {}
    for (m, uid), r in res.items():
        if uid not in STIM: continue
        q, frag = score(r.get("response") or "", STIM[uid][tkey])
        v = "EMPTY" if not (r.get("response") or "").strip() else vd(q)
        agg[m][uid[:2]][v] += 1
        meta[m]["lat"].append(r.get("latency_s") or 0)
        meta[m]["out"].append((r.get("usage") or {}).get("completion") or 0)
        if v == "EMPTY": meta[m]["empty"] += 1
        detail[(m, uid)] = {"v": v, "q": round(q, 3), "frag": frag}
    return agg, meta, detail

jpagg, jpmeta, jpdet = summarize(jpres, JP, "ja")
yuagg, yumeta, yudet = summarize(yures, YU, "yue")

def med(x): 
    x = sorted(x); return x[len(x)//2] if x else 0

def table(agg, meta, name):
    print("="*92); print(name)
    print(f"{'model':<24}{'T1':<12}{'T2':<12}{'T3':<12}{'OK/30':<8}{'空':<5}{'中位秒':<8}{'中位输出'}")
    print("-"*92)
    for m in sorted(agg):
        a = agg[m]; tot = sum(sum(c.values()) for c in a.values())
        cells = [f"{a[t]['OK']}O/{a[t]['PART']}P" for t in ("T1","T2","T3")]
        ok = sum(a[t]['OK'] for t in a)
        print(f"{m:<24}{cells[0]:<12}{cells[1]:<12}{cells[2]:<12}"
              f"{ok}/{tot:<6}{meta[m]['empty']:<5}{med(meta[m]['lat']):<8.0f}{med(meta[m]['out'])}")
    print()

table(jpagg, jpmeta, "日语（30 条 × 3 模型）")
table(yuagg, yumeta, "粤语（30 条 × 3 模型）")

# ---------- follow-up experiment ----------
nudge = {}
for line in open("results_jp_nudge_T2.jsonl", encoding="utf-8"):
    r = json.loads(line)
    q, frag = score(r.get("response") or "", JP[r["uid"]]["ja"])
    nudge[r["uid"]] = {"v": vd(q) if (r.get("response") or "").strip() else "EMPTY", "q": round(q,3)}
print("="*92); print("日语追问实验（T2 十条，Gemini）")
c = collections.Counter(nudge[u]["v"] for u in nudge)
print(f"  追问后: OK {c['OK']}/10  PART {c['PART']}/10  FAIL {c['FAIL']}/10  EMPTY {c['EMPTY']}/10")
print()

# ---------- cross-linguistic ----------
print("="*92); print("跨语言对照（Gemini）")
print(f"{'语言':<8}{'保留率':<10}{'桶/符号':<12}{'音节范围':<12}{'OK':<10}{'OK+PART'}")
print("-"*92)
rows = [
    ("日语", "35–42%", "103→7", "12–29 摩拉", jpagg["gemini-4-neon"]),
    ("普通话", "67–71%", "1331→163", "10–14 音节", None),
    ("粤语", "76–82%", "1452→258", "8–13 音节", yuagg["gemini-4-neon"]),
]
for name, ret, buck, rng, a in rows:
    if a is None:
        print(f"{name:<8}{ret:<10}{buck:<12}{rng:<12}{'80/96':<10}{'84/96'}")
    else:
        ok = sum(a[t]['OK'] for t in a); pt = sum(a[t]['PART'] for t in a)
        print(f"{name:<8}{ret:<10}{buck:<12}{rng:<12}{f'{ok}/30':<10}{f'{ok+pt}/30'}")

json.dump({
  "jp": {m: {t: dict(jpagg[m][t]) for t in jpagg[m]} for m in jpagg},
  "jp_meta": {m: {"median_latency_s": med(jpmeta[m]["lat"]),
                  "median_output_tokens": med(jpmeta[m]["out"]),
                  "empty": jpmeta[m]["empty"]} for m in jpmeta},
  "yue": {m: {t: dict(yuagg[m][t]) for t in yuagg[m]} for m in yuagg},
  "yue_meta": {m: {"median_latency_s": med(yumeta[m]["lat"]),
                   "median_output_tokens": med(yumeta[m]["out"]),
                   "empty": yumeta[m]["empty"]} for m in yumeta},
  "nudge": nudge,
  "jp_detail": {f"{m}|{u}": v for (m,u),v in jpdet.items()},
  "yue_detail": {f"{m}|{u}": v for (m,u),v in yudet.items()},
}, open("pack_stats.json","w"), ensure_ascii=False, indent=1)
print("\n→ pack_stats.json 已写出")
