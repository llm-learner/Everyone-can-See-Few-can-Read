"""k-best lattice decoding (parent pointers to avoid tuple copying): used to determine the number of candidates K required for the audit."""
import sys, json, math, heapq, re, time
sys.path.insert(0, '.'); sys.path.insert(0, '.libs')
import wordlevel as W

LAM = 1.0
PUNCT = re.compile(r'[，。！？、；：""''（）《》,.!?;:()"\'\-]')
def strip(s): return PUNCT.sub('', s)

def kbest(sig, idx, ZT, cap=200000, tmax=120.0):
    """Emit (string, weight) in descending weight order, deduplicated. Returns the result list and whether it was truncated."""
    N = len(sig); E = W.build_edges(sig, idx)
    lgZ = math.log(ZT); lw = math.log(LAM)
    heap = [(0.0, 0, None, None)]   # (neg, pos, word, parent)
    seen = set(); out = []; t0 = time.time(); truncated = False
    while heap:
        if len(out) >= cap: truncated = True; break
        if time.time() - t0 > tmax: truncated = True; break
        neg, i, word, parent = heapq.heappop(heap)
        if i == N:
            ws = []
            w, p = word, parent
            while w is not None:
                ws.append(w); w, p = p
            s = ''.join(reversed(ws))
            if s not in seen:
                seen.add(s); out.append((s, -neg))
            continue
        for j, w, lf in E.get(i, ()):
            heapq.heappush(heap, (neg - (lf - lgZ + lw), j, w, (i, word, parent)))
    return out, truncated

def main():
    items = json.load(open('stimuli.json'))['items']
    by_uid = {it['uid']: it for it in items}
    rows = [json.loads(l) for l in open('results_v2.jsonl')]
    fails = [r for r in rows if r['model_requested'] == 'deepseek-v4.1-flash'
             and r['tier'] in ('T2', 'T3') and not (r.get('response') or '').strip()]
    vocab = W.load_subtlex(); idx = W.index_vocab(vocab); ZT = sum(vocab.values())
    print(f'失败 {len(fails)} 条 | 词表 {len(vocab):,}')

    res = []
    for r in fails[:8]:
        it = by_uid[r['uid']]
        sig = [(s['final'], s['tone']) for s in it['syllables']]
        tgt = strip(r['text'])
        t0 = time.time()
        cand, trunc = kbest(sig, idx, ZT, cap=20000, tmax=60)
        dt = time.time() - t0
        rank = next((k+1 for k, (s, _) in enumerate(cand) if s == tgt), None)
        print(f"  {r['uid']} {r['tier']} n={len(sig)} 枚举 {len(cand)} 条 {dt:.1f}s 截断={trunc}")
        print(f"     目标 {tgt[:26]}  名次={rank}")
        res.append({'uid': r['uid'], 'tier': r['tier'], 'n': len(sig),
                    'rank': rank, 'ncand': len(cand), 'trunc': trunc, 'sec': round(dt,1)})
    json.dump(res, open('/tmp/rank_test.json','w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
