#!/usr/bin/env python3
"""Cantonese word-level analysis (self-contained): build word frequencies from HKCanCor, then run the same lattice + word-frequency entropy as for Mandarin."""
import json, math, glob, statistics
from collections import defaultdict, Counter

CTJ = json.load(open('pylibs/pycantonese/data/rime_cantonese/chars_to_jyutping.json'))
INIT = ['ng', 'gw', 'kw', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l',
        'g', 'k', 'h', 'w', 'z', 'c', 's', 'j']


def parse_syl(s):
    """'wong4' -> ('ong', 4)"""
    if not s or len(s) < 2 or not s[-1].isdigit():
        return None
    tone = int(s[-1])
    body = s[:-1]
    for ini in INIT:
        if body.startswith(ini) and len(body) > len(ini):
            body = body[len(ini):]
            break
    return (body, tone)


# self-check
assert parse_syl('wong4') == ('ong', 4), parse_syl('wong4')
assert parse_syl('m4') == ('m', 4), parse_syl('m4')
assert parse_syl('go1') == ('o', 1), parse_syl('go1')
assert parse_syl('sik6') == ('ik', 6), parse_syl('sik6')
print('自检通过: wong4->(ong,4)  m4->(m,4)  go1->(o,1)  sik6->(ik,6)')


def sig_of(word):
    out = []
    for ch in word:
        jy = CTJ.get(ch)
        if not jy:
            return None
        r = parse_syl(jy.split()[0])
        if not r:
            return None
        out.append(r)
    return tuple(out)


assert sig_of('黃') == (('ong', 4),), sig_of('黃')
assert sig_of('唔') == (('m', 4),), sig_of('唔')
print('自检通过: 黃->(ong,4)  唔->(m,4)')

# ---- word frequencies ----
freq = Counter()
files = sorted(glob.glob('pylibs/pycantonese/data/hkcancor/*.cha'))
for fp in files:
    cur = []
    for line in open(fp, encoding='utf-8', errors='replace'):
        if line.startswith('*'):
            if cur:
                freq.update(cur)
            body = line.split(':', 1)[1] if ':' in line else ''
            cur = [t for t in body.split() if t and all('\u4e00' <= c <= '\u9fff' for c in t)]
        elif line.startswith('%') or line.startswith('@') or line.startswith('\t'):
            continue
        elif cur:
            cur += [t for t in line.split() if t and all('\u4e00' <= c <= '\u9fff' for c in t)]
    if cur:
        freq.update(cur)
print(f'HKCanCor {len(files)} 文件，词型 {len(freq):,}，词次 {sum(freq.values()):,}')

charf = Counter()
for w, n in freq.items():
    for c in w:
        charf[c] += n

s2w = defaultdict(list)
for w, n in freq.items():
    if len(w) > 4:
        continue
    s = sig_of(w)
    if s:
        s2w[s].append((w, n))
added = 0
for c, cn in charf.items():
    s = sig_of(c)
    if s and not any(x[0] == c for x in s2w[s]):
        s2w[s].append((c, max(cn, 1)))
        added += 1
print(f'补入单字 {added}，可编码词 {sum(len(v) for v in s2w.values()):,}，签名 {len(s2w):,}')
assert s2w.get((('ong', 4),)), '仍缺 ong4'
print(f"ong4 桶有 {len(s2w[(('ong',4),)])} 个词")
ZT = sum(freq.values())


# ---- word lattice (same setup as Mandarin) ----
def build_edges(sig, s2w):
    N = len(sig)
    E = defaultdict(list)
    for i in range(N):
        for k in range(1, N - i + 1):
            for w, n in s2w.get(tuple(sig[i:i + k]), ()):
                E[i].append((i + k, w, math.log(n)))
    return E


def lse(a, b):
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    m = max(a, b)
    return m + math.log1p(math.exp(-abs(a - b)))


def entropy(E, N, ZT, lam=1.0):
    lgZ = math.log(ZT)
    lw_extra = math.log(lam)
    A = [-math.inf] * (N + 1)
    A[0] = 0.0
    for i in range(N):
        if A[i] == -math.inf:
            continue
        for j, w, lw in E[i]:
            A[j] = lse(A[j], A[i] + lw - lgZ + lw_extra)
    if A[N] == -math.inf:
        return None
    B = [-math.inf] * (N + 1)
    B[N] = 0.0
    for i in range(N - 1, -1, -1):
        for j, w, lw in E[i]:
            if B[j] != -math.inf:
                B[i] = lse(B[i], (lw - lgZ + lw_extra) + B[j])
    Elog = 0.0
    for i in range(N):
        if A[i] == -math.inf:
            continue
        for j, w, lw in E[i]:
            if B[j] == -math.inf:
                continue
            wgt = lw - lgZ + lw_extra
            Elog += math.exp(A[i] + wgt + B[j] - A[N]) * wgt
    return A[N] - Elog


items = json.load(open('yue_stimuli_30.json'))['items']
res = []
for it in items:
    sig = []
    ok = True
    for s in it['carrier'].split():
        r = parse_syl(s)
        if not r:
            ok = False
            break
        sig.append(r)
    if not ok:
        print(f"  {it['id']} 载体解析失败")
        continue
    E = build_edges(sig, s2w)
    H = entropy(E, len(sig), ZT)
    res.append(dict(id=it['id'], tier=it['tier'], n=len(sig), H=H,
                    bits=it.get('bits'), yue=it['yue'],
                    edges=sum(len(v) for v in E.values())))

print(f"\n{'id':<8}{'档':<4}{'音节':>4}{'无约束':>8}{'词层H':>8}{'2^H':>10}")
print('-' * 46)
for r in res:
    h = f"{r['H']:.2f}" if r['H'] is not None else '不可达'
    v = f"{2 ** r['H']:,.0f}" if r['H'] is not None else '—'
    print(f"{r['id']:<8}{r['tier']:<4}{r['n']:>4}{(r['bits'] or 0):>8.1f}{h:>8}{v:>10}")

hs = [r['H'] for r in res if r['H'] is not None]
ks = [r['bits'] for r in res if r.get('bits')]
if hs:
    print(f"\n粤语词层中位 H = {statistics.median(hs):.2f} 比特 = {2 ** statistics.median(hs):,.0f} 候选  (n={len(hs)}/{len(res)})")
    if ks:
        print(f"粤语无约束中位 = {statistics.median(ks):.2f} 比特")
        print(f"词层砍掉       = {statistics.median(ks) - statistics.median(hs):.1f} 比特")
json.dump(res, open('yue_lattice.json', 'w'), ensure_ascii=False, indent=1)
