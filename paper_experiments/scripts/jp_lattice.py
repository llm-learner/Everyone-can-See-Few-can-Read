#!/usr/bin/env python3
"""Japanese word-level analysis: Leipzig word frequencies + JMdict readings, running the same word lattice + word-frequency entropy as for Mandarin/Cantonese."""
import json, math, gzip, statistics, re
from collections import defaultdict

BASE = {
 'あ':'a','い':'i','う':'u','え':'e','お':'o',
 'か':'ka','き':'ki','く':'ku','け':'ke','こ':'ko',
 'さ':'sa','し':'shi','す':'su','せ':'se','そ':'so',
 'た':'ta','ち':'chi','つ':'tsu','て':'te','と':'to',
 'な':'na','に':'ni','ぬ':'nu','ね':'ne','の':'no',
 'は':'ha','ひ':'hi','ふ':'fu','へ':'he','ほ':'ho',
 'ま':'ma','み':'mi','む':'mu','め':'me','も':'mo',
 'や':'ya','ゆ':'yu','よ':'yo',
 'ら':'ra','り':'ri','る':'ru','れ':'re','ろ':'ro',
 'わ':'wa','ゐ':'i','ゑ':'e','を':'o',
 'が':'ga','ぎ':'gi','ぐ':'gu','げ':'ge','ご':'go',
 'ざ':'za','じ':'ji','ず':'zu','ぜ':'ze','ぞ':'zo',
 'だ':'da','ぢ':'ji','づ':'zu','で':'de','ど':'do',
 'ば':'ba','び':'bi','ぶ':'bu','べ':'be','ぼ':'bo',
 'ぱ':'pa','ぴ':'pi','ぷ':'pu','ぺ':'pe','ぽ':'po',
 'ゔ':'vu',
 'ぁ':'a','ぃ':'i','ぅ':'u','ぇ':'e','ぉ':'o',
}
DIGRAPH = {
 'きゃ':'kya','きゅ':'kyu','きょ':'kyo','しゃ':'sha','しゅ':'shu','しょ':'sho',
 'ちゃ':'cha','ちゅ':'chu','ちょ':'cho','にゃ':'nya','にゅ':'nyu','にょ':'nyo',
 'ひゃ':'hya','ひゅ':'hyu','ひょ':'hyo','みゃ':'mya','みゅ':'myu','みょ':'myo',
 'りゃ':'rya','りゅ':'ryu','りょ':'ryo','ぎゃ':'gya','ぎゅ':'gyu','ぎょ':'gyo',
 'じゃ':'ja','じゅ':'ju','じょ':'jo','びゃ':'bya','びゅ':'byu','びょ':'byo',
 'ぴゃ':'pya','ぴゅ':'pyu','ぴょ':'pyo',
}


def to_hira(s):
    out = []
    for ch in s:
        o = ord(ch)
        out.append(chr(o - 0x60) if 0x30A1 <= o <= 0x30F6 else ch)
    return ''.join(out)


def morae(kana):
    """Kana string -> [(vowel symbol), ...]; returns None if unparseable."""
    h = to_hira(kana)
    out = []
    i = 0
    while i < len(h):
        ch = h[i]
        if ch in 'っ':
            out.append('Q'); i += 1; continue
        if ch in 'ん':
            out.append('N'); i += 1; continue
        if ch == 'ー':
            if not out:
                return None
            out.append(out[-1]); i += 1; continue
        if i + 1 < len(h) and h[i + 1] in 'ゃゅょぁぃぅぇぉ' and (ch + h[i + 1]) in DIGRAPH:
            out.append(DIGRAPH[ch + h[i + 1]][-1]); i += 2; continue
        if ch in BASE:
            out.append(BASE[ch][-1]); i += 1; continue
        return None
    return tuple(out)


def is_kana(s):
    return all('\u3040' <= c <= '\u30ff' or c == 'ー' for c in s)


# ---------------- word frequencies ----------------
freq = {}
path = 'dicts/jp/jpn_news_2020_10K/jpn_news_2020_10K-words.txt'
with open(path, encoding='utf-8') as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 3:
            continue
        try:
            n = int(p[2])
        except ValueError:
            continue
        freq[p[1]] = n
print(f'Leipzig 词型 {len(freq):,}，词次 {sum(freq.values()):,}')

# ---------------- readings ----------------
reading = {}
print('解析 JMdict…', flush=True)
with gzip.open('dicts/jp/JMdict_e.gz', 'rb') as f:
    buf = []
    for raw in f:
        line = raw.decode('utf-8', 'replace')
        if '<entry>' in line:
            buf = []
        buf.append(line)
        if '</entry>' in line:
            keb = re.findall(r'<keb>([^<]+)</keb>', ''.join(buf))
            reb = re.findall(r'<reb>([^<]+)</reb>', ''.join(buf))
            if reb:
                for k in keb:
                    reading.setdefault(k, reb[0])
            elif keb:
                for k in keb:
                    reading.setdefault(k, k)
print(f'JMdict 读音条目 {len(reading):,}')

# ---------------- build signatures ----------------
s2w = defaultdict(list)
skipped = 0
for w, n in freq.items():
    if len(w) > 8:
        continue
    kana = w if is_kana(w) else reading.get(w)
    if not kana:
        skipped += 1
        continue
    sig = morae(kana)
    if not sig:
        skipped += 1
        continue
    s2w[sig].append((w, n))
print(f'可编码词 {sum(len(v) for v in s2w.values()):,}，签名 {len(s2w):,}，缺读音 {skipped:,}')
ZT = sum(n for v in s2w.values() for _, n in v)
print(f'可用词次 {ZT:,}')


# ---------------- word lattice ----------------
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
    lx = math.log(lam)
    A = [-math.inf] * (N + 1); A[0] = 0.0
    for i in range(N):
        if A[i] == -math.inf:
            continue
        for j, w, lw in E[i]:
            A[j] = lse(A[j], A[i] + lw - lgZ + lx)
    if A[N] == -math.inf:
        return None
    B = [-math.inf] * (N + 1); B[N] = 0.0
    for i in range(N - 1, -1, -1):
        for j, w, lw in E[i]:
            if B[j] != -math.inf:
                B[i] = lse(B[i], (lw - lgZ + lx) + B[j])
    Elog = 0.0
    for i in range(N):
        if A[i] == -math.inf:
            continue
        for j, w, lw in E[i]:
            if B[j] == -math.inf:
                continue
            wgt = lw - lgZ + lx
            Elog += math.exp(A[i] + wgt + B[j] - A[N]) * wgt
    return A[N] - Elog


items = json.load(open('jp_stimuli_30.json'))
res = []
for it in items:
    sig = tuple(it['carrier'].split())
    E = build_edges(sig, s2w)
    H = entropy(E, len(sig), ZT)
    res.append(dict(id=it['id'], tier=it['tier'], n=len(sig), H=H,
                    bits=it.get('bits'), ja=it['ja'],
                    edges=sum(len(v) for v in E.values())))

print(f"\n{'id':<8}{'档':<4}{'摩拉':>4}{'无约束':>8}{'词层H':>8}{'2^H':>10}")
print('-' * 46)
for r in res:
    h = f"{r['H']:.2f}" if r['H'] is not None else '不可达'
    v = f"{2 ** r['H']:,.0f}" if r['H'] is not None else '—'
    print(f"{r['id']:<8}{r['tier']:<4}{r['n']:>4}{(r['bits'] or 0):>8.1f}{h:>8}{v:>10}")

hs = [r['H'] for r in res if r['H'] is not None]
ks = [r['bits'] for r in res if r.get('bits')]
if hs:
    print(f"\n日语词层中位 H = {statistics.median(hs):.2f} 比特 = {2 ** statistics.median(hs):,.0f} 候选  (n={len(hs)}/{len(res)})")
    if ks:
        print(f"日语无约束中位 = {statistics.median(ks):.2f} 比特")
        print(f"词层砍掉       = {statistics.median(ks) - statistics.median(hs):.1f} 比特")
json.dump(res, open('jp_lattice.json', 'w'), ensure_ascii=False, indent=1)
