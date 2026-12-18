"""For the T2/T3 items DeepSeek failed on: compute the lattice rank of the true sentence and save the candidates that fit into a single request."""
import sys, json, math, heapq, re, time
sys.path.insert(0, '.'); sys.path.insert(0, '.libs')
import wordlevel as W
from lattice_kbest import kbest, strip

CAP = 50000
SAVE_K = 600          # only export candidates for items whose rank is <= 600

def main():
    items = json.load(open('stimuli.json'))['items']
    by_uid = {it['uid']: it for it in items}
    rows = [json.loads(l) for l in open('results_v2.jsonl')]
    fails = [r for r in rows if r['model_requested'] == 'deepseek-v4.1-flash'
             and r['tier'] in ('T2','T3') and not (r.get('response') or '').strip()]
    vocab = W.load_subtlex(); idx = W.index_vocab(vocab); ZT = sum(vocab.values())
    print(f'条目 {len(fails)} | 词表 {len(vocab):,} | 上限 {CAP:,}', flush=True)

    out = []; t0 = time.time()
    for n, r in enumerate(fails, 1):
        it = by_uid[r['uid']]; sig = [(s['final'], s['tone']) for s in it['syllables']]
        tgt = strip(r['text'])
        cand, trunc = kbest(sig, idx, ZT, K=CAP)
        rank = next((k+1 for k,(s,_) in enumerate(cand) if s == tgt), None)
        rec = {'uid': r['uid'], 'tier': r['tier'], 'n': len(sig), 'target': tgt,
               'carrier': r['carrier'], 'rank': rank, 'ncand': len(cand), 'trunc': trunc}
        if rank and rank <= SAVE_K:
            rec['options'] = [s for s, _ in cand[:SAVE_K]]
        out.append(rec)
        print(f"  [{n:>2}/{len(fails)}] {r['uid']} {r['tier']} n={len(sig)} "
              f"名次={rank} ({time.time()-t0:.0f}s)", flush=True)
        if n % 5 == 0:
            json.dump(out, open('audit_items.json','w'), ensure_ascii=False, indent=1)
    json.dump(out, open('audit_items.json','w'), ensure_ascii=False, indent=1)
    ok=[r for r in out if r['rank']]
    print(f"\n可定位 {len(ok)}/{len(out)}；名次 ≤ {SAVE_K} 的 {sum(1 for r in ok if r['rank']<=SAVE_K)} 条")
    if ok:
        import statistics as st
        print(f"名次中位 {st.median([r['rank'] for r in ok]):.0f}  最小 {min(r['rank'] for r in ok)}  最大 {max(r['rank'] for r in ok)}")

if __name__ == '__main__':
    main()
