#!/usr/bin/env python3
"""L2 reverse-lookup probe: 9 models x 12 buckets = 108 calls.

Asks: which Han characters have final X and tone Y? Tests whether a model
can look a pronunciation back up into its candidate character set.
"""
import sys, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, '.libs')
import stimuli_gen as G
import runner_core as core

BUCKETS = [('i',4),('i',3),('ao',4),('an',1),('ü',4),('eng',1),
           ('ai',4),('ong',1),('iou',4),('üe',4),('a',3),('e',5)]
NAME = {1:'第一声',2:'第二声',3:'第三声',4:'第四声',5:'轻声'}
MT, CONC = 2048, 12

MODELS = {
    "gpt-6.2-sol":         {"proto":"oai","effort":"max"},
    "gpt-6.2-astra":       {"proto":"oai","effort":"max"},
    "gemini-4-neon":       {"proto":"oai","effort":"max"},
    "grok-4.7":            {"proto":"oai","effort":"max"},
    "glm-5.3":          {"proto":"oai","effort":"max"},
    "deepseek-v4.1-flash": {"proto":"oai","effort":"max"},
    "kimi-k3.1-pro":       {"proto":"oai","thinking":True},
    "qwen4-max":           {"proto":"oai"},
    "claude-opus-5-5":     {"proto":"ant","reserve":4096},
}

def one(task):
    m, f, t, bucket = task
    prompt = (f'普通话里韵母是「{f}」、声调是{NAME[t]}的汉字有哪些？'
              f'最多列举 50 个，每行一个，只列汉字，不要解释，不要思考过程。')
    core.throttle()
    raw, el, err, _ = core.send(m, MODELS[m], prompt, MT, 180)
    if err:
        return dict(model=m, final=f, tone=t, error=err[:100], elapsed=round(el,1))
    text, think, usage, stop, *_ = core.parse(MODELS[m], raw)
    listed, seen = [], set()
    for c in (text or ''):
        if '\u4e00' <= c <= '\u9fff' and c not in seen:
            seen.add(c); listed.append(c)
    hit = [c for c in listed if c in bucket]
    return dict(model=m, final=f, tone=t, bucket=len(bucket), listed=len(listed),
                hit=len(hit), recall=len(hit)/max(len(bucket),1),
                precision=len(hit)/max(len(listed),1), stop=stop,
                elapsed=round(el,1), think_tokens=usage.get('reasoning'),
                chars=listed)

def main():
    cf = G.load_freq()[0]
    common = {c for c,n in cf.items() if n>=50}
    by_final,_ = G.load_buckets(common)
    done_set = set()
    try:
        for line in open('probe_l2.jsonl', encoding='utf-8'):
            d = json.loads(line)
            done_set.add((d['model'], d['final'], d['tone']))
    except FileNotFoundError:
        pass
    tasks = [(m,f,t,by_final[(f,t)]) for m in MODELS for f,t in BUCKETS
             if (m,f,t) not in done_set]
    print(f'待跑 {len(tasks)} 次（已完成 {len(done_set)}）', flush=True)
    done = 0
    with ThreadPoolExecutor(CONC) as ex:
        futs = [ex.submit(one, t) for t in tasks]
        for fu in as_completed(futs):
            r = fu.result()
            done += 1
            with open('probe_l2.jsonl','a',encoding='utf-8') as fh:
                fh.write(json.dumps(r, ensure_ascii=False)+'\n')
            tag = r.get('error', f'桶{r.get("bucket",0):>3} 列{r.get("listed",0):>3} '
                                 f'中{r.get("hit",0):>3} 召回{r.get("recall",0):>6.1%} '
                                 f'{r.get("elapsed",0):>5.0f}s')
            print(f'[{done}/{len(tasks)}] {r["model"]:<22} {r["final"]}{r["tone"]}  {tag}', flush=True)
    print('\n完成', flush=True)

if __name__ == '__main__':
    main()
