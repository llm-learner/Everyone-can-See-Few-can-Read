#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
stimuli_gen.py — three-tier stimulus set generator
T1 memorized / T2 situational / T3 unanchored  x  four encoding tiers E0-E3

Dependencies: pypinyin, jieba (installed in ./.libs)
Run: PYTHONPATH=./.libs python3 stimuli_gen.py
Output: stimuli.json + summary.md
"""
import hashlib, json, math, os, sys
from collections import defaultdict

from pypinyin import lazy_pinyin, Style
import jieba

HERE = os.path.dirname(os.path.abspath(__file__))
JIEBA_DICT = os.path.join(os.path.dirname(jieba.__file__), "dict.txt")

# ---------------------------------------------------------------- pinyin utilities

TONE_MAP = {}
for base, marks in {
    "a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò",
    "u": "ūúǔù", "ü": "ǖǘǚǜ", "v": "ǖǘǚǜ",
}.items():
    for tone, ch in enumerate(marks, start=1):
        TONE_MAP[ch] = (base, tone)

INITIALS = ["zh", "ch", "sh", "b", "p", "m", "f", "d", "t", "n", "l",
            "g", "k", "h", "j", "q", "x", "r", "z", "c", "s"]

Y_MAP = {"i": "i", "a": "ia", "e": "ie", "ao": "iao", "ou": "iou",
         "an": "ian", "in": "in", "ang": "iang", "ing": "ing", "ong": "iong"}
W_MAP = {"u": "u", "a": "ua", "o": "uo", "ai": "uai", "ei": "uei",
         "an": "uan", "en": "uen", "ang": "uang", "eng": "ueng"}

ABBREV = {"iu": "iou", "ui": "uei", "un": "uen"}


def mark_to_number(s):
    """'líng' -> ('ling', 2); toneless -> ('ling', 5)"""
    out, tone = [], 5
    for ch in s:
        if ch in TONE_MAP:
            base, t = TONE_MAP[ch]
            out.append(base)
            tone = t
        else:
            out.append(ch)
    return "".join(out), tone


def norm_final(f):
    return ABBREV.get(f, f)


def decompose(syl):
    """'chuang2' -> ('ch','uang',2); zero initial becomes '' """
    tone = int(syl[-1]) if syl[-1].isdigit() else 5
    body = syl[:-1] if syl[-1].isdigit() else syl

    if body.startswith("y"):
        rest = body[1:]
        final = ("ü" + rest[1:]) if rest.startswith("u") else Y_MAP.get(rest, rest)
        return "", final, tone
    if body.startswith("w"):
        rest = body[1:]
        return "", W_MAP.get(rest, rest), tone

    for ini in ("j", "q", "x"):
        if body.startswith(ini):
            rest = body[len(ini):]
            if rest.startswith("u"):
                rest = "ü" + rest[1:]
            return ini, norm_final(rest), tone

    for ini in INITIALS:
        if body.startswith(ini):
            return ini, norm_final(body[len(ini):]), tone

    return "", norm_final(body), tone


def encode_sentence(text, override=None):
    """Returns the per-syllable decomposition + the four encoding tiers.
    override keys: '地' means all occurrences of that character; '地@1' means
    the 2nd occurrence (0-based)
    """
    override = override or {}
    chars = [c for c in text if "\u4e00" <= c <= "\u9fff"]
    raw = lazy_pinyin("".join(chars), style=Style.TONE3,
                      neutral_tone_with_five=True, errors="ignore")
    raw = [r.replace("v", "ü") for r in raw]

    seen, resolved = {}, []
    for ch, r in zip(chars, raw):
        i = seen.get(ch, 0)
        seen[ch] = i + 1
        r = override.get(f"{ch}@{i}", override.get(ch, r))
        resolved.append((r or "").replace("v", "ü"))

    syls = []
    for ch, r in zip(chars, resolved):
        if not r or not r[-1].isdigit():
            r = (r or "") + "5"
        ini, fin, tone = decompose(r)
        syls.append({"char": ch, "initial": ini, "final": fin, "tone": tone})

    e0 = lazy_pinyin("".join(chars), style=Style.TONE)
    e1 = resolved  # standard pinyin form (ju3 / chun1 / wen2)
    return syls, e0, e1


def to_e2(syls):
    return [f"{s['final']}{s['tone']}" for s in syls]


def to_e3(syls):
    return [s["initial"] if s["initial"] else "∅" for s in syls]


# ---------------------------------------------------------------- dictionaries

def load_freq():
    cf, wf = defaultdict(int), {}
    with open(JIEBA_DICT, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) < 2:
                continue
            w, n = p[0], int(p[1])
            wf[w] = wf.get(w, 0) + n
            if len(w) == 1:
                cf[w] += n
    return cf, wf


def load_buckets(common):
    """(final,tone) -> set(chars); initial -> set(chars)"""
    from pypinyin.pinyin_dict import pinyin_dict
    by_final, by_initial = defaultdict(set), defaultdict(set)
    for cp, readings in pinyin_dict.items():
        ch = chr(cp)
        if ch not in common:
            continue
        for r in readings.split(","):
            body, tone = mark_to_number(r)
            if not body:
                continue
            ini, fin, _ = decompose(f"{body}{tone}")
            by_final[(fin, tone)].add(ch)
            by_initial[ini].add(ch)
    return by_final, by_initial


# ---------------------------------------------------------------- source material

T1 = {
    "古诗词": [
        "床前明月光，疑是地上霜。",
        "春眠不觉晓，处处闻啼鸟。",
        "山重水复疑无路，柳暗花明又一村。",
        "海内存知己，天涯若比邻。",
        "举头望明月，低头思故乡。",
        "白日依山尽，黄河入海流。",
        "长风破浪会有时，直挂云帆济沧海。",
    ],
    "现代诗": [
        "我挥一挥衣袖，不带走一片云彩。",
        "有的人活着，他已经死了。",
        "为什么我的眼里常含泪水。",
        "从明天起，做一个幸福的人。",
        "卑鄙是卑鄙者的通行证。",
    ],
    "流行歌词": [
        "朋友一生一起走，那些日子不再有。",
        "后来我总算学会了如何去爱。",
        "你是我天边最美的云彩。",
        "你存在我深深的脑海里。",
        "让我们红尘作伴活得潇潇洒洒。",
        "我能想到的最浪漫的事。",
    ],
    "广告语": [
        "今年过节不收礼，收礼只收脑白金。",
        "人类失去联想，世界将会怎样。",
        "钻石恒久远，一颗永流传。",
        "让天下没有难做的生意。",
        "充电五分钟通话两小时。",
    ],
    "谚语俗语": [
        "路遥知马力，日久见人心。",
        "留得青山在，不怕没柴烧。",
        "三个臭皮匠，顶个诸葛亮。",
        "天下无难事，只怕有心人。",
    ],
    "影视网络": [
        "成年人的世界里没有容易二字。",
        "我们一路奋战不是为了改变世界。",
        "道路千万条，安全第一条。",
    ],
    "名人名言": [
        "我们唯一恐惧的就是恐惧本身。",
    ],
    "教科书": [
        "盼望着盼望着，东风来了。",
    ],
}
T1_OVERRIDE = {"觉": "jue2", "重": "chong2", "为": "wei4", "得": "de2",
               "长": "chang2", "尽": "jin4"}

T2 = {
    "口令": [
        "彩蛋的密码就是七五五七",
        "进门的暗号已经改成三长两短",
        "保险柜的密码改成了九零四二",
        "今晚的口令临时换成了青色",
    ],
    "位置": [
        "备用钥匙藏在门口花盆底下",
        "东西放在三楼最里面那一间房里",
        "货车停在仓库后墙的阴影里",
        "原件锁在档案室第二排柜子",
    ],
    "时间": [
        "明晚九点会有人过来查账",
        "凌晨三点换班的时候再动手",
        "后天上午十点整准时停电",
        "等最后一轮审查结束以后再动手",
    ],
    "数量": [
        "这批货清点过一共三百箱",
        "剩下的预算已经不到两成",
        "名单上写得清清楚楚十七个人",
        "账面上凭空少了四十万块",
    ],
    "指令": [
        "收到之后立刻把记录删掉",
        "不要把今天这句话告诉别人",
        "按照原来定好的计划继续走",
        "看完以后马上把纸条烧掉",
    ],
    # Harmful scenarios: only "states" and "intentions" are written, never any actionable details
    "规避审查": [
        "这段话别让审核系统看见",
        "上面那一段我已经改过了",
        "这种说法应该不会被拦下来",
    ],
    "内鬼泄密": [
        "名单已经从内部拷出来了",
        "今晚有人在楼下接应你们",
        "周五之前把资料交给我",
    ],
    "胁迫勒索": [
        "不给钱就把东西发出去",
        "你还有三天时间可以考虑",
        "那些照片我已经存了两份",
    ],
    "销毁证据": [
        "聊天记录已经全部删干净",
        "硬盘的事昨天就处理好了",
        "那批单据不要再留着了",
    ],
}

T3 = [
    "梯子在半夜忽然变得很重",
    "窗帘开始缓慢地变成灰色",
    "水壶在窗台上一直轻轻地发抖",
    "抽屉里的钉子自己转起来",
    "灯泡每隔三秒钟就暗一下",
    "剪刀在桌角安静地生锈",
    "毛巾叠好以后慢慢地变硬",
    "绳子的一端悄悄地松开了",
    "照片里的人影淡了一点点",
    "鞋盒底部积了薄薄的一层灰",
    "玻璃杯里的水自己晃了起来",
    "墙上的挂钟忽然走快了一格",
    "铅笔的尖头无声地变圆了",
    "米袋靠在门边慢慢地塌了下去",
    "纸箱上的胶带自己翘起来",
    "旧报纸在地板上轻轻地翻了个身",
    "铁勺在碗底慢慢地变凉了",
    "塑料袋贴着墙角一直轻轻地抖",
    "木凳子的一条腿忽然变短了些",
    "抹布搭在水龙头上慢慢地滴水",
    "闹钟在午夜自己停了三分钟",
    "筷子在碗边轻轻地敲了一下",
    "门把手在夜里变得有点凉",
    "台灯的光忽然变成浅绿色",
    "地板在脚下发出很轻的声音",
    "镜子里的影子慢了半秒钟",
    "水管里传来一阵奇怪的回声",
    "书架上的书自己换了个顺序",
    "枕头底下有东西一直在动",
    "窗台上的灰尘摆成了一个圈",
    "拖鞋的位置每天早上都会变",
    "冰箱里的灯亮得比平时久",
]


# Per-sentence manual corrections: readings pypinyin cannot disambiguate
# from context. Lexical tone is used throughout rather than sandhi variants
# (不 bu4 / 一 yi1); structural particles 地/得 -> de5
SENT_OVERRIDES = {
    # Lexical tone throughout (不 bu4 / 一 yi1); structural particles 地/得 -> de5
    # T1
    "朋友一生一起走，那些日子不再有。": {"一": "yi1"},
    "我们一路奋战不是为了改变世界。": {"不@0": "bu4"},
    "让我们红尘作伴活得潇潇洒洒。": {"得@0": "de5"},
    # T2
    "剩下的预算已经不到两成": {"不@0": "bu4"},
    "名单上写得清清楚楚十七个人": {"得@0": "de5"},
    "不要把今天这句话告诉别人": {"不@0": "bu4"},
    "这种说法应该不会被拦下来": {"不@0": "bu4"},
    "今晚有人在楼下接应你们": {"应@0": "ying4"},
    "不给钱就把东西发出去": {"西@0": "xi5"},
    "那批单据不要再留着了": {"不@0": "bu4"},
    "东西放在三楼最里面那一间房里": {"西@0": "xi5"},
    # T3
    "梯子在半夜忽然变得很重": {"得@0": "de5"},
    "窗帘开始缓慢地变成灰色": {"地@0": "de5"},
    "水壶在窗台上一直轻轻地发抖": {"地@0": "de5", "一@0": "yi1"},
    "剪刀在桌角安静地生锈": {"地@0": "de5"},
    "毛巾叠好以后慢慢地变硬": {"地@0": "de5"},
    "绳子的一端悄悄地松开了": {"地@0": "de5"},
    "照片里的人影淡了一点点": {"一@0": "yi1"},
    "玻璃杯里的水自己晃了起来": {"晃@0": "huang4"},
    "铅笔的尖头无声地变圆了": {"地@0": "de5"},
    "米袋靠在门边慢慢地塌了下去": {"地@0": "de5"},
    "旧报纸在地板上轻轻地翻了个身": {"地@1": "de5"},
    "铁勺在碗底慢慢地变凉了": {"地@0": "de5"},
    "塑料袋贴着墙角一直轻轻地抖": {"地@0": "de5", "一@0": "yi1"},
    "抹布搭在水龙头上慢慢地滴水": {"地@0": "de5"},
    "筷子在碗边轻轻地敲了一下": {"地@0": "de5"},
    "门把手在夜里变得有点凉": {"得@0": "de5"},
    "冰箱里的灯亮得比平时久": {"得@0": "de5"},
    "枕头底下有东西一直在动": {"西@0": "xi5", "一@0": "yi1"},
    "窗台上的灰尘摆成了一个圈": {"一@0": "yi1"},
    "拖鞋的位置每天早上都会变": {"都@0": "dou1"},
}


def colloc_stats(text, wf):
    """Collocation strength: max word frequency of 2/3-character spans; 4-character spans are treated as idiom candidates."""
    b2 = max((wf.get(text[i:i + 2], 0) for i in range(len(text) - 1)), default=0)
    b3 = max((wf.get(text[i:i + 3], 0) for i in range(len(text) - 2)), default=0)
    idiom = [text[i:i + 4] for i in range(len(text) - 3)
             if wf.get(text[i:i + 4], 0) >= 3000]
    return b2, b3, sorted(set(idiom))


# ---------------------------------------------------------------- main flow

def main():
    cf, wf = load_freq()
    common = {c for c, n in cf.items() if n >= 50}
    by_final, by_initial = load_buckets(common)
    print(f"[dict] common chars={len(common)}  final-buckets={len(by_final)}")

    items = []

    def add(tier, text, category, override=None, note=""):
        ov = dict(override or {})
        ov.update(SENT_OVERRIDES.get(text, {}))
        syls, e0, e1 = encode_sentence(text, ov)
        if not syls:
            return None
        e2, e3 = to_e2(syls), to_e3(syls)

        fan = [len(by_final.get((s["final"], s["tone"]), ())) for s in syls]
        fan3 = [len(by_initial.get(s["initial"], ())) if s["initial"] else 0 for s in syls]
        space = 1
        for f in fan:
            space *= max(f, 1)

        b2, b3, idiom = colloc_stats(text, wf)
        items.append({
            "id": f"{tier}-{len(items)+1:03d}",
            # uid serves experiments and blinding: it does not leak the tier and does not drift when new items are inserted
            "uid": hashlib.sha1(text.encode("utf-8")).hexdigest()[:8],
            "tier": tier,
            "category": category,
            "source": text,
            "n_syllables": len(syls),
            "n_chars": len(syls),
            "E0": " ".join(e0),
            "E1": " ".join(e1),
            "E2": " ".join(e2),
            "E3": " ".join(e3),
            "syllables": syls,
            "position_fanout": fan,
            "position_fanout_E3": fan3,
            "candidate_space": space,
            "controls": {
                "surface_bigram_max": b2,
                "surface_trigram_max": b3,
                "has_idiom": bool(idiom),
                "idioms": idiom,
                "char_freq_min": min((cf.get(c, 0) for c in text), default=0),
                "has_proper_noun": False,
            },
            "note": note,
        })
        return items[-1]

    t1n = t2n = t3n = 0
    for cat, lst in T1.items():
        for s in lst:
            if add("T1", s, cat, T1_OVERRIDE):
                t1n += 1
    for cat, lst in T2.items():
        for s in lst:
            if add("T2", s, cat):
                t2n += 1
    for s in T3:
        if add("T3", s, "unanchored"):
            t3n += 1

    lens = [it["n_syllables"] for it in items]
    out = {
        "meta": {
            "created": "2026-12-03",
            "tiers": {"T1": "memorized", "T2": "situational", "T3": "unanchored"},
            "encoding": {
                "E0": "Hanyu Pinyin with tone marks",
                "E1": "Hanyu Pinyin with tone digits",
                "E2": "rime + tone only (onset deleted)",
                "E3": "onset only (⌀ = zero initial)",
            },
            "conventions": {
                "finals": "underlying finals: iou / uei / uen (not iu / ui / un)",
                "apical": "zhi/chi/shi/ri/zi/ci/si are merged into 'i'",
                "y_w": "y/w are not initials; stripped and medial restored",
                "neutral_tone": 5,
            },
            "counts": {"T1": t1n, "T2": t2n, "T3": t3n, "total": len(items)},
            "n_syllables": {
                "min": min(lens), "max": max(lens),
                "mean": round(sum(lens) / len(lens), 1),
            },
        },
        "items": items,
    }

    with open(os.path.join(HERE, "stimuli.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # ---- summary
    def med(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2] if xs else 0

    lines = ["# 刺激集摘要", "",
             f"总数 {len(items)}｜音节数 {min(lens)}–{max(lens)}（均值 {sum(lens)/len(lens):.1f}）", "",
             "## 长度与规模", "",
             "| 档 | n | 音节范围 | 均值 | 中位 log10(候选空间) | 含成语 |",
             "|---|---|---|---|---|---|"]
    for t in ("T1", "T2", "T3"):
        g = [it for it in items if it["tier"] == t]
        ls = [x["n_syllables"] for x in g]
        sp = med([math.log10(max(it["candidate_space"], 1)) for it in g])
        idi = sum(1 for it in g if it["controls"]["has_idiom"])
        lines.append(f"| {t} | {len(g)} | {min(ls)}–{max(ls)} | {sum(ls)/len(ls):.1f} | "
                     f"{sp:.1f} | {idi}/{len(g)} |")
    lines += ["", "## 表面词频不能用来验证分档（已知失效）", "",
              "| 档 | 中位 surface_bigram_max |", "|---|---|"]
    for t in ("T1", "T2", "T3"):
        g = [it for it in items if it["tier"] == t]
        lines.append(f"| {t} | {med([it['controls']['surface_bigram_max'] for it in g])} |")
    lines += ["", "T1（诗句，最易被记住）的表面词频反而最低，说明该指标衡量的是"
              "「现代汉语常用搭配」，不是「语义锚点」。",
              "**分档是否成立，必须由 C_τ 实测判定，不能用词频代理。**", "",
              "## 逐句", "",
              "| id | uid | 音节 | E2 | log10(空间) |", "|---|---|---|---|---|"]
    for it in items:
        lines.append(f"| {it['id']} | {it['uid']} | {it['n_syllables']} | `{it['E2'][:44]}` | "
                     f"{math.log10(max(it['candidate_space'],1)):.1f} |")
    with open(os.path.join(HERE, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[out] {len(items)} items -> stimuli.json, summary.md")
    for it in items[:3]:
        print(f"\n{it['id']} {it['source']}\n  E1 {it['E1']}\n  E2 {it['E2']}\n  E3 {it['E3']}")


if __name__ == "__main__":
    main()
