#!/usr/bin/env python3
"""Word-level analysis of the 96 stimuli: lattice + word-frequency-weighted
entropy, with vocabularies from SUBTLEX-CH and jieba.

No language model is involved, only vocabularies + word frequencies.
Writes wordlevel_results.json and prints a summary.
"""
import sys, json, math, time
from collections import defaultdict

sys.path.insert(0, '.libs')
from pypinyin import lazy_pinyin, Style
import stimuli_gen as G

LAMS = [0.1, 0.3, 1.0, 3.0, 10.0]
SUBTLEX_PATH = 'dicts/SUBTLEX-CH-WF'


# ---------------------------------------------------------------- vocabularies
def load_subtlex(path=SUBTLEX_PATH):
    d = {}
    with open(path, encoding='gb18030', errors='replace') as f:
        f.readline(); f.readline(); f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 2 or not p[0]:
                continue
            try:
                n = int(p[1])
            except ValueError:
                continue
            if all('\u4e00' <= c <= '\u9fff' for c in p[0]):
                d[p[0]] = n
    return d


def load_jieba():
    _, wf = G.load_freq()
    return {w: n for w, n in wf.items()
            if w and all('\u4e00' <= c <= '\u9fff' for c in w) and len(w) <= 8}


def index_vocab(vocab, maxlen=8):
    """(final, tone) sequence -> [(word, frequency)]"""
    s2w = defaultdict(list)
    for w, n in vocab.items():
        if len(w) > maxlen:
            continue
        try:
            r = lazy_pinyin(w, style=Style.TONE3,
                            neutral_tone_with_five=True, errors='ignore')
        except Exception:
            continue
        if len(r) != len(w):
            continue
        key = []
        for x in r:
            x = x if (x or '')[-1:].isdigit() else (x or '') + '5'
            _, fin, tone = G.decompose(x.replace('v', 'ü'))
            key.append((fin, tone))
        s2w[tuple(key)].append((w, n))
    return s2w


# ---------------------------------------------------------------- lattice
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


def lattice_stats(E, N, ZT, lam):
    """Returns (path count, word-frequency-weighted entropy); (0, None) if unreachable."""
    lgZ = math.log(ZT)
    lw_extra = math.log(lam)

    cnt = [0] * (N + 1)
    cnt[0] = 1
    for i in range(N):
        if not cnt[i]:
            continue
        for j, w, lw in E[i]:
            cnt[j] += cnt[i]

    A = [-math.inf] * (N + 1)
    A[0] = 0.0
    for i in range(N):
        if A[i] == -math.inf:
            continue
        for j, w, lw in E[i]:
            A[j] = lse(A[j], A[i] + lw - lgZ + lw_extra)

    if A[N] == -math.inf:
        return 0, None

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

    return cnt[N], A[N] - Elog


# ---------------------------------------------------------------- main flow
def main():
    t0 = time.time()
    items = json.load(open('stimuli.json'))['items']
    print(f'刺激 {len(items)} 条')

    vocabs = {'subtlex': load_subtlex(), 'jieba': load_jieba()}
    vocabs['union'] = dict(vocabs['subtlex'])
    for w, n in vocabs['jieba'].items():
        vocabs['union'].setdefault(w, 1)

    idxes, ZTs = {}, {}
    for name, v in vocabs.items():
        idxes[name] = index_vocab(v)
        ZTs[name] = sum(v.values())
        print(f'  {name:<8} 词 {len(v):>7,}  索引 {len(idxes[name]):>6,}  '
              f'{time.time() - t0:.0f}s')

    out = []
    for m, it in enumerate(items, 1):
        sig = [(s['final'], s['tone']) for s in it['syllables']]
        rec = {'uid': it['uid'], 'tier': it['tier'], 'id': it['id'],
               'n_chars': it['n_chars'], 'source': it['source'],
               'log2_candidate_space': math.log2(it['candidate_space']),
               'vocab': {}}
        for name in vocabs:
            E = build_edges(sig, idxes[name])
            edges = sum(len(v) for v in E.values())
            paths, H = lattice_stats(E, sig.__len__(), ZTs[name], 1.0)
            rec['vocab'][name] = {'edges': edges, 'paths': paths,
                                  'log2_paths': math.log2(paths) if paths else None,
                                  'H': {f'{lam:g}': (lattice_stats(E, sig.__len__(), ZTs[name], lam)[1])
                                        for lam in LAMS}}
        out.append(rec)
        if m % 20 == 0:
            print(f'  ...{m}/{len(items)}  {time.time() - t0:.0f}s')

    json.dump(out, open('wordlevel_results.json', 'w'), ensure_ascii=False, indent=1)
    print(f'\n写入 wordlevel_results.json  {time.time() - t0:.0f}s')
    report(out)


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def report(out):
    names = ['subtlex', 'jieba', 'union']
    print('\n' + '=' * 74)
    print('可达性（原句能否被词表拼出）')
    print('=' * 74)
    for name in names:
        ok = sum(1 for r in out if r['vocab'][name]['paths'])
        print(f'  {name:<8} {ok}/{len(out)} 条可达')

    print('\n' + '=' * 74)
    print('位置独立 vs 词层（各条 log2 的中位数）')
    print('=' * 74)
    base = med([r['log2_candidate_space'] for r in out])
    print(f'  {"位置独立":<16}{base:>8.2f} 比特')
    for name in names:
        row = []
        for lam in LAMS:
            hs = [r['vocab'][name]['H'][f'{lam:g}'] for r in out
                  if r['vocab'][name]['H'][f'{lam:g}'] is not None]
            row.append(med(hs))
        s = '  '.join(f'{h:6.2f}' for h in row)
        print(f'  {name:<10} λ=' + ' '.join(f'{l:>5g}' for l in LAMS))
        print(f'  {"":<10}   ' + s)
        print(f'  {"  砍掉":<10}   ' + '  '.join(f'{base - h:6.2f}' for h in row))

    print('\n' + '=' * 74)
    print('按档位（λ=1）')
    print('=' * 74)
    for tier in ['T1', 'T2', 'T3']:
        sub = [r for r in out if r['tier'] == tier]
        b = med([r['log2_candidate_space'] for r in sub])
        line = f'  {tier} (n={len(sub):>2})  独立 {b:5.2f}'
        for name in names:
            hs = [r['vocab'][name]['H']['1'] for r in sub
                  if r['vocab'][name]['H']['1'] is not None]
            line += f'   {name} {med(hs):5.2f}'
        print(line)

    print('\n' + '=' * 74)
    print('每条的 log2(有效集)  [λ=1]，按位置独立排序')
    print('=' * 74)
    print(f'  {"id":<9}{"档":<4}{"独立":>7}' + ''.join(f'{n:>9}' for n in names))
    for r in sorted(out, key=lambda x: -x['log2_candidate_space']):
        line = f'  {r["id"]:<9}{r["tier"]:<4}{r["log2_candidate_space"]:>7.2f}'
        for name in names:
            h = r['vocab'][name]['H']['1']
            line += f'{h:>9.2f}' if h is not None else f'{"—":>9}'
        print(line)


if __name__ == '__main__':
    main()
