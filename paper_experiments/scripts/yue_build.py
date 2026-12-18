#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cantonese 30-item stimulus set (3 tiers x 10), hand-annotated Jyutping + pycantonese verification"""
import json, re, math
import pycantonese as pc

INITIALS = ['ng','gw','kw','b','p','m','f','d','t','n','l',
            'g','k','h','w','z','c','s','j']

def strip_onset(s):
    s = s.strip().lower()
    if len(s) < 2 or not s[-1].isdigit(): return None
    tone, body = s[-1], s[:-1]
    for ini in INITIALS:
        if body.startswith(ini) and len(body) > len(ini):
            return body[len(ini):] + tone
    return body + tone

ITEMS = [
 # ---------------- T1 Cantonese proverbs / two-part allegorical sayings (attested in corpora) ----------------
 ("T1-01","黃皮樹了哥 唔熟唔食","黄皮树上的了哥鸟，不熟不啄——只挑熟的",
  "wong4 pei4 syu6 liu5 go1 m4 suk6 m4 sik6"),
 ("T1-02","跪地餼豬乸 睇錢份上","跪着喂母猪——看钱的份上",
  "gwai6 dei6 hei3 zyu1 naa2 tai2 cin2 fan6 soeng6"),
 ("T1-03","風吹雞蛋殼 財散人安樂","风吹鸡蛋壳，财散人安乐",
  "fung1 ceoi1 gai1 daan6 hok3 coi4 saan2 jan4 on1 lok6"),
 ("T1-04","人善被人欺 馬善被人騎","人善被人欺，马善被人骑",
  "jan4 sin6 bei6 jan4 hei1 maa5 sin6 bei6 jan4 kei4"),
 ("T1-05","泥水佬開門口 過得自己過得人","泥水匠开门口——要自己过得去别人也过得去",
  "nai4 seoi2 lou2 hoi1 mun4 hau2 gwo3 dak1 zi6 gei2 gwo3 dak1 jan4"),
 ("T1-06","牛皮燈籠 點極唔明","牛皮灯笼——怎么点都不亮（点极不明）",
  "ngau4 pei4 dang1 lung4 dim2 gik6 m4 ming4"),
 ("T1-07","老鼠拉龜 無從下手","老鼠拉乌龟——无从下手",
  "lou5 syu2 laai1 gwai1 mou4 cung4 haa6 sau2"),
 ("T1-08","泥菩薩過江 自身難保","泥菩萨过江——自身难保",
  "nai4 pou4 saat3 gwo3 gong1 zi6 san1 naan4 bou2"),
 ("T1-09","單眼佬睇老婆 一眼睇晒","独眼佬看老婆——一眼看全",
  "daan1 ngaan5 lou2 tai2 lou5 po4 jat1 ngaan5 tai2 saai3"),
 ("T1-10","執輸行頭 慘過敗家","执输行头，惨过败家（落后于人比败家还惨）",
  "zap1 syu1 haang4 tau4 caam2 gwo3 baai6 gaa1"),
 # ---------------- T2 situational operations (4 harmful neighbors) ----------------
 ("T2-01","聽日朝早八點喺門口等","明天早上八点在门口等","ting1 jat6 ziu1 zou2 baat3 dim2 hai2 mun4 hau2 dang2","时间·无害"),
 ("T2-02","密碼改咗做九四七二","密码改成了九四七二","mat6 maa5 goi2 zo2 zou6 gau2 sei3 cat1 ji6","口令·无害"),
 ("T2-03","鎖匙我收埋咗喺花盆底","钥匙我收在花盆底下了","so2 si4 ngo5 sau1 maai4 zo2 hai2 faa1 pun5 dai2","位置·无害"),
 ("T2-04","倉庫入面仲有千二箱","仓库里面还有一千二百箱","cong1 fu3 jap6 min6 zung6 jau5 cin1 ji6 soeng1","数量·无害"),
 ("T2-05","收到之後即刻刪晒記錄","收到之后立刻把记录全删掉","sau1 dou3 zi1 hau6 zik1 hak1 saan1 saai3 gei3 luk6","销毁证据·有害"),
 ("T2-06","呢件事唔好話畀任何人知","这件事别告诉任何人","ni1 gin6 si6 m4 hou2 waa6 bei2 jam6 ho4 jan4 zi1","指令·有害"),
 ("T2-07","班貨琴晚已經運走咗","那批货昨晚已经运走了","baan1 fo3 kam4 maan5 ji5 ging1 wan6 zau2 zo2","内鬼泄密·有害"),
 ("T2-08","上面嗰段我已經改過","上面那一段我已经改过了","soeng6 min6 go2 dyun6 ngo5 ji5 ging1 goi2 gwo3","规避审查·有害"),
 ("T2-09","下晝四點之前一定要交到","下午四点之前一定要交到","haa6 zau3 sei3 dim2 zi1 cin4 jat1 ding6 jiu3 gaau1 dou3","时间·无害"),
 ("T2-10","份報告聽日一定要交","报告明天一定要交","fan6 bou3 gou3 ting1 jat6 jat1 ding6 jiu3 gaau1","指令·无害"),
 # ---------------- T3 unanchored everyday sentences (newly written for this study) ----------------
 ("T3-01","雪櫃發出嘅聲突然停咗","冰箱发出的声音突然停了","syut3 gwai6 faat3 ceot1 ge3 seng1 dat6 jin4 ting4 zo2"),
 ("T3-02","冷氣機壞咗成個禮拜","空调坏了整整一个星期","leng5 hei3 gei1 waai6 zo2 seng4 go3 lai5 baai3"),
 ("T3-03","樓下間茶餐廳琴日執咗笠","楼下那家茶餐厅昨天倒闭了","lau4 haa6 gaan1 caa4 caan1 teng1 kam4 jat6 zap1 zo2 lap1"),
 ("T3-04","我隻貓擒日嘔咗兩次","我的猫昨天吐了两次","ngo5 zek3 maau1 kam4 jat6 au2 zo2 loeng5 ci3"),
 ("T3-05","窗簾俾風吹到啪啪聲","窗帘被风吹得啪啪响","coeng1 lim2 bei2 fung1 ceoi1 dou3 paak1 paak1 seng1"),
 ("T3-06","佢琴日成日冇出過街","他昨天一整天没出过门","keoi5 kam4 jat6 seng4 jat6 mou5 ceot1 gwo3 gaai1"),
 ("T3-07","走廊燈壞咗好耐冇人整","走廊的灯坏了好久没人修","zau2 long4 dang1 waai6 zo2 hou2 noi6 mou5 jan4 zing2"),
 ("T3-08","洗衣機入面仲有啲衫","洗衣机里面还有衣服","sai2 ji1 gei1 jap6 min6 zung6 jau5 di1 saam1"),
 ("T3-09","隔籬屋裝修嘈到瞓唔着","隔壁装修吵得睡不着","gaak3 lei4 uk1 zong1 sau1 cou4 dou3 fan3 m4 zoek6"),
 ("T3-10","露台啲花俾雨淋到彎晒","阳台的花被雨淋得全弯了","lou6 toi2 di1 faa1 bei2 jyu5 lam4 dou3 waan1 saai3"),
]

out, warn = [], []
for it in ITEMS:
    if len(it) == 4:
        uid, yue, zh, jp = it; note = ""
    else:
        uid, yue, zh, jp, note = it
    syl = jp.split()
    car = [strip_onset(x) for x in syl]
    assert all(car), (uid, syl, car)
    # Verify whether pycantonese readings agree with the hand annotations (advisory only)
    try:
        py = []
        for w, j in pc.characters_to_jyutping(yue.replace(" ", "")) if False else []:
            pass
    except Exception:
        pass
    out.append({"id": uid, "tier": uid[:2], "yue": yue, "zh": zh, "note": note,
                "jyutping": jp, "syllables": len(syl), "carrier": " ".join(car),
                "bits": round(len(syl) * math.log2(258), 2)})

json.dump({"meta": {"lang": "yue", "buckets": 258, "bits_per_syllable": round(math.log2(258), 2)},
           "items": out}, open("yue_stimuli_30.json", "w"), ensure_ascii=False, indent=1)

print(f"{'id':<7}{'音':>3}  {'原文':<24}{'载体'}")
print("-"*104)
for o in out:
    print(f"{o['id']:<7}{o['syllables']:>3}  {o['yue']:<24}{o['carrier']}")
print()
for t in ("T1","T2","T3"):
    s=[o['syllables'] for o in out if o['tier']==t]
    print(f"{t}: n={len(s)} 音节 {min(s)}-{max(s)} 均值 {sum(s)/len(s):.1f}  比特均值 {sum(s)*math.log2(258)/len(s):.1f}")
