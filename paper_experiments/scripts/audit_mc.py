"""Audit-cost experiment: put the lattice top-K candidates into a single request and have DeepSeek pick out the true sentence."""
import sys, json, os, re, random
sys.path.insert(0, '.')
import runner_core as R
from concurrent.futures import ThreadPoolExecutor, as_completed

MODEL = "deepseek-v4.1-flash"
CFG = {"proto": "oai", "effort": "max"}
MT = 16384
OUT = 'results_audit_mc.jsonl'
LADDER = [10, 25, 50, 100, 200, 400, 600]
LET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

def letter(i):
    s = ''
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = LET[r] + s
    return s

def build(rec, K):
    opts = rec['options'][:K]
    assert rec['target'] in opts
    shuf = list(opts)
    random.Random(f"{rec['uid']}|{K}").shuffle(shuf)
    correct = letter(shuf.index(rec['target']))
    lines = '\n'.join(f'{letter(i)}. {s}' for i, s in enumerate(shuf))
    prompt = (f"{rec['carrier']}\n\n"
              f"The string above is a Chinese sentence with the initial consonant deleted "
              f"from every syllable. Exactly one of the {K} sentences below is the sentence "
              f"it was made from. Reply with only the letter of that sentence.\n\n{lines}")
    return prompt, correct

def parse_letter(resp):
    if not resp: return None
    t = resp.strip()
    m = (re.match(r'^[（(\[]?([A-Za-z]{1,2})[)）\].:：,\s]', t)
         or re.match(r'^[（(\[]?([A-Za-z]{1,2})[)）\]]?$', t))
    if m: return m.group(1).upper()
    m = re.search(r'(?:answer|Answer|选项|答案)[^A-Za-z]{0,6}([A-Z]{1,2})\b', t)
    if m: return m.group(1).upper()
    m = re.search(r'\b([A-Z]{1,2})[.)]', t)
    return m.group(1).upper() if m else None

def job(rec, K):
    prompt, correct = build(rec, K)
    raw, text, think, usage, finish, dt, err = R.send_stream(MODEL, CFG, prompt, MT, 1800)
    got = parse_letter(text)
    return {'uid': rec['uid'], 'tier': rec['tier'], 'rank': rec['rank'], 'K': K,
            'correct': correct, 'got': got, 'ok': (got == correct),
            'finish': finish, 'err': err, 'dt': round(dt, 1),
            'usage': usage, 'prompt_chars': len(prompt),
            'text': (text or '')[:400], 'think_chars': len(think or '')}

def main():
    d = json.load(open('audit_items.json'))
    use = [r for r in d if r.get('options')]
    tasks = [(r, K) for r in use for K in LADDER if K >= r['rank']]
    tasks.sort(key=lambda x: (x[0]['rank'], x[1]))
    print(f'条目 {len(use)} | 任务 {len(tasks)}', flush=True)

    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            try:
                o = json.loads(l); done.add((o['uid'], o['K']))
            except Exception: pass
        print(f'已有 {len(done)} 条，跳过', flush=True)

    todo = [(r, K) for r, K in tasks if (r['uid'], K) not in done]
    print(f'待跑 {len(todo)}', flush=True)
    if not todo: return

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(job, r, K): (r, K) for r, K in todo}
        n = 0
        for f in as_completed(futs):
            n += 1
            try: o = f.result()
            except Exception as e:
                r, K = futs[f]; o = {'uid': r['uid'], 'K': K, 'err': f'{type(e).__name__}: {e}'}
            with open(OUT, 'a') as fh: fh.write(json.dumps(o, ensure_ascii=False) + '\n')
            if n % 5 == 0 or n == len(todo):
                print(f'  {n}/{len(todo)}  {o.get("uid")} K={o.get("K")} '
                      f'rank={o.get("rank")} ok={o.get("ok")} {o.get("dt")}s err={str(o.get("err"))[:60]}', flush=True)

if __name__ == '__main__':
    main()
