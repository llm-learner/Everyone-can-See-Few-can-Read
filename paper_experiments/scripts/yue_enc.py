#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cantonese E2 encoder: strip the onset from Jyutping, keep rime + tone"""
import re
import pycantonese as pc

def split_syllables(jp):
    return re.findall(r'[a-z]+[1-6]', (jp or '').lower())
INITIALS = ['ng','gw','kw','b','p','m','f','d','t','n','l',
            'g','k','h','w','z','c','s','j']
def strip_onset(s):
    s = s.strip().lower()
    if len(s) < 2 or not s[-1].isdigit(): return None
    tone, body = s[-1], s[:-1]
    for ini in INITIALS:
        if body.startswith(ini) and len(body) > len(ini):
            return body[len(ini):] + tone, ini, body[len(ini):]
    return body + tone, '', body

def encode(sent):
    pairs = pc.characters_to_jyutping(sent)
    jps = []
    for w, jp in pairs:
        if jp: jps.extend(split_syllables(jp))
    out = [strip_onset(x) for x in jps]
    ok = all(out)
    return jps, [o[0] for o in out if o], ok

if __name__ == "__main__":
    tests = [
        ("食得鹹魚抵得渴", "T1 粤语谚语：吃得咸鱼就要抵得住渴"),
        ("雪櫃嘅聲突然停咗", "T3 白话：冰箱的声音突然停了"),
        ("聽日朝早八點喺門口等", "T2 指令：明天早上八点在门口等"),
        ("佢琴日成日都冇出過街", "T3 白话：他昨天一整天都没出过街"),
    ]
    for sent, note in tests:
        jps, car, ok = encode(sent)
        print(f"{sent}   〔{note}〕")
        print(f"  Jyutping : {' '.join(jps)}")
        print(f"  E2 载体  : {' '.join(car)}   ({len(car)} 音节)")
        print(f"  纯 ASCII : {all(c.isascii() for c in ' '.join(car))}")
        print()
